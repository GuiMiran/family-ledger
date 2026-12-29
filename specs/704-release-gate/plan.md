# Plan
1. `.github/workflows/release-gate.yml` con dos trabajos. `QA gate` descarga family-ledger-qa en un commit fijo y ejecuta `gate/run_stack.sh`. `QA integration` se ejecuta solo al fusionar en `main`.
2. Integración vive en un proyecto de Railway separado, `family-ledger-integracion`, que sigue `main`. Al arrancar publica el commit en `/commit.txt`; es configuración de ese entorno y no del producto.
3. El trabajo de integración firma accesos de quince minutos con el secreto `INTEGRATION_JWT_SECRET`, que solo sirve en integración. No se ejecuta en pull requests.
4. `docs/operations/release-gate.md` explica el recorrido y el paso a producción.

Riesgos: la puerta solo bloquea si GitHub exige sus comprobaciones en `main`, algo que activa el propietario. Cambiar el commit fijado de QA requiere un cambio visible aquí.
Vuelta atrás: revertir el flujo; el producto no depende de él.
