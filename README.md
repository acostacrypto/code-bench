# Code Bench

Punto de partida para mediciones locales con bibliotecas de criptografía
poscuántica. Por ahora solo incluye el entorno Docker; no incluye benchmarks
ni bindings Python para liboqs.

## Uso

Requiere Docker con BuildKit y acceso a Internet:

```sh
docker build -t code-bench:local .
docker run --rm -it -v "$PWD:/work" -w /work code-bench:local
```

Comprueba el entorno con `openssl version`, `openssl list -providers` y
`python3 --version`. Instala las dependencias futuras en un entorno virtual.

## Alcance y reproducibilidad

Esta receta es una copia adaptada de `pqc-gateway/docker/Dockerfile.gateway`
(ver `LICENSE`), no una exportación exacta del contenedor local `pqc`, que
utilizaba Ubuntu 26.04. Se usan Ubuntu 24.04 por digest, OpenSSL 3.5.10 con
SHA-256 y commits de liboqs 0.16.0 y oqs-provider 0.12.0. Se conserva la
adaptación local X25519-BIKE-L1 del gateway. Los paquetes APT no están fijados:
no se garantiza reconstrucción idéntica. Registra arquitectura, hardware y
versiones para interpretar mediciones.

La imagen no contiene claves del contenedor original. No subas claves,
credenciales ni resultados sensibles. Las bibliotecas OQS son experimentales:
este entorno no es apto para tráfico ni secretos reales.
