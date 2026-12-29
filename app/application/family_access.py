# @spectra US-012
# @spectra BR-016
# @spectra US-015
# @spectra BR-020
"""Personal links and device sessions of one family. Secrets are stored only as SHA-256."""
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.infrastructure.db.orm import AccessSession, Family, FamilyHome, FamilyMember, SignupLink

SESSION_DAYS = 180
UNOPENED_LINK_DAYS = 30
SIGNUP_LINK_DAYS = 30
MAX_PEOPLE = 20
MAX_HOMES = 20
OPERATOR_NAME = "Administración"


def digest(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def find_session(session: Session, token: str, operator_digest: str | None):
    row = session.execute(
        select(FamilyMember, AccessSession).join(AccessSession, AccessSession.member_id == FamilyMember.id)
        .where(AccessSession.token_sha256 == digest(token), AccessSession.expires_at > _now())
    ).one_or_none()
    if row is None:
        return None
    member, device = row
    # Changing the operator link must also close whatever the previous one opened.
    if member.role == "operator" and member.link_sha256 != operator_digest:
        return None
    return member, device


def member_by_link(session: Session, link_digest: str) -> FamilyMember | None:
    """Lock the person so that revoking and entering cannot interleave."""
    member = session.execute(
        select(FamilyMember).where(FamilyMember.link_sha256 == link_digest, FamilyMember.role == "member")
        .with_for_update()
    ).scalar_one_or_none()
    if member is None:
        return None
    if member.link_expires_at is not None:
        if session.scalar(select(FamilyMember.id).where(
                FamilyMember.id == member.id, FamilyMember.link_expires_at > _now())) is None:
            return None
        member.link_expires_at = None
    return member


def operator_member(session: Session, family_id: uuid.UUID, link_digest: str) -> FamilyMember | None:
    if session.execute(select(Family.id).where(Family.id == family_id).with_for_update(key_share=True)).first() is None:
        return None
    member = session.execute(select(FamilyMember).where(
        FamilyMember.family_id == family_id, FamilyMember.role == "operator")).scalar_one_or_none()
    if member is None:
        member = FamilyMember(family_id=family_id, name=OPERATOR_NAME, role="operator", link_sha256=link_digest)
        session.add(member)
        session.flush()
    elif member.link_sha256 != link_digest:
        close_sessions(session, member)
        member.link_sha256 = link_digest
    return member


def open_session(session: Session, member: FamilyMember, current: str | None) -> str:
    """Reuse this device's session when it already belongs to the same person."""
    now = _now()
    device = session.execute(select(AccessSession).where(
        AccessSession.token_sha256 == digest(current))).scalar_one_or_none() if current else None
    if device is not None and device.member_id != member.id:
        session.delete(device)
        device = None
    session.execute(delete(AccessSession).where(
        AccessSession.member_id == member.id, AccessSession.expires_at <= now)
        .execution_options(synchronize_session="fetch"))
    if device is not None and session.scalar(select(AccessSession.id).where(AccessSession.id == device.id)):
        token = current
    else:
        token = secrets.token_urlsafe(32)
        device = AccessSession(member_id=member.id, token_sha256=digest(token))
        session.add(device)
    device.expires_at = now + timedelta(days=SESSION_DAYS)
    member.last_seen_at = now
    return token


def close_sessions(session: Session, member: FamilyMember) -> None:
    session.execute(delete(AccessSession).where(AccessSession.member_id == member.id))


def close_device(session: Session, token: str) -> None:
    session.execute(delete(AccessSession).where(AccessSession.token_sha256 == digest(token)))


def list_members(session: Session, family_id: uuid.UUID):
    devices = (select(AccessSession.member_id, func.count().label("devices"))
               .where(AccessSession.expires_at > _now()).group_by(AccessSession.member_id).subquery())
    return session.execute(
        select(FamilyMember, func.coalesce(devices.c.devices, 0))
        .outerjoin(devices, devices.c.member_id == FamilyMember.id)
        .where(FamilyMember.family_id == family_id)
        .order_by(FamilyMember.role.desc(), FamilyMember.created_at, FamilyMember.id)).all()


def own_member(session: Session, family_id: uuid.UUID, member_id: uuid.UUID) -> FamilyMember | None:
    return session.execute(select(FamilyMember).where(
        FamilyMember.id == member_id, FamilyMember.family_id == family_id).with_for_update()).scalar_one_or_none()


def administers(session: Session, member: FamilyMember) -> bool:
    return member.role == "operator" or session.scalar(select(FamilyHome.family_id).where(
        FamilyHome.owner_id == member.id, FamilyHome.family_id == member.family_id)) is not None


def lock_family(session: Session, family_id: uuid.UUID) -> None:
    """Exclusive among access changes, yet compatible with foreign keys: someone entering holds
    their own row and may need the family's key, so a full lock here could deadlock with them."""
    session.execute(select(Family.id).where(Family.id == family_id).with_for_update(key_share=True))


def add_member(session: Session, family_id: uuid.UUID, name: str) -> tuple[FamilyMember, str] | None:
    """The caller holds the family lock."""
    people = session.scalar(select(func.count()).select_from(FamilyMember).where(
        FamilyMember.family_id == family_id, FamilyMember.role == "member"))
    if people >= MAX_PEOPLE:
        return None
    member = FamilyMember(family_id=family_id, name=name, role="member")
    link = renew_link(member)
    session.add(member)
    session.flush()
    return member, link


def renew_link(member: FamilyMember) -> str:
    link = secrets.token_urlsafe(32)
    member.link_sha256 = digest(link)
    member.link_expires_at = _now() + timedelta(days=UNOPENED_LINK_DAYS)
    member.last_seen_at = None
    return link


def remove_member(session: Session, member: FamilyMember) -> None:
    close_sessions(session, member)
    session.delete(member)


def list_homes(session: Session):
    devices = (select(AccessSession.member_id, func.count().label("devices"))
               .where(AccessSession.expires_at > _now()).group_by(AccessSession.member_id).subquery())
    usable = or_(FamilyMember.link_expires_at.is_(None), FamilyMember.link_expires_at > _now())
    return session.execute(
        select(Family.id, Family.name, FamilyMember, func.coalesce(devices.c.devices, 0), usable)
        .join(FamilyHome, FamilyHome.family_id == Family.id)
        .join(FamilyMember, FamilyMember.id == FamilyHome.owner_id)
        .outerjoin(devices, devices.c.member_id == FamilyMember.id)
        .order_by(FamilyHome.created_at, Family.id)).all()


def signup_link(session: Session, family_id: uuid.UUID) -> SignupLink | None:
    return session.scalar(select(SignupLink).where(SignupLink.family_id == family_id, SignupLink.expires_at > _now()))


def new_signup_link(session: Session, family_id: uuid.UUID) -> tuple[SignupLink, str]:
    """Replace the shared link, so the previous one stops registering homes."""
    lock_family(session, family_id)
    link = secrets.token_urlsafe(32)
    row = session.merge(SignupLink(family_id=family_id, link_sha256=digest(link),
                                   expires_at=_now() + timedelta(days=SIGNUP_LINK_DAYS)))
    session.flush()
    return row, link


def drop_signup_link(session: Session, family_id: uuid.UUID) -> None:
    session.execute(delete(SignupLink).where(SignupLink.family_id == family_id))


def signup_allowed(session: Session, link_digest: str) -> bool:
    """Lock the shared link: registrations run one by one and turning it off waits for them."""
    return session.execute(select(SignupLink.family_id).where(
        SignupLink.link_sha256 == link_digest, SignupLink.expires_at > _now()).with_for_update()).first() is not None


def add_home(session: Session, name: str, owner: str) -> tuple[FamilyMember, str] | None:
    """The caller holds the shared link lock."""
    if session.scalar(select(func.count()).select_from(FamilyHome)) >= MAX_HOMES:
        return None
    family = Family(name=name)
    session.add(family)
    session.flush()
    member, link = add_member(session, family.id, owner)
    member.link_expires_at = None  # Its owner is already inside; the link is for coming back.
    session.add(FamilyHome(family_id=family.id, owner_id=member.id))
    session.flush()
    return member, link


def home_owner(session: Session, family_id: uuid.UUID) -> FamilyMember | None:
    """Lock the family before the person, in the same order everywhere."""
    lock_family(session, family_id)
    return session.execute(
        select(FamilyMember).join(FamilyHome, FamilyHome.owner_id == FamilyMember.id)
        .where(FamilyHome.family_id == family_id).with_for_update(of=FamilyMember)).scalar_one_or_none()


def close_home(session: Session, owner: FamilyMember) -> None:
    """Nobody of the home can enter; its data and its owner's place are kept."""
    for member in session.scalars(select(FamilyMember).where(
            FamilyMember.family_id == owner.family_id, FamilyMember.id != owner.id).with_for_update()).all():
        remove_member(session, member)
    close_sessions(session, owner)
    renew_link(owner)  # The new secret is discarded: no valid link remains.
    owner.link_expires_at = _now()
