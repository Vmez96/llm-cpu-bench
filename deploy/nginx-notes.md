# Notas de nginx

- Publica Open WebUI con HTTPS y deja llama-server solo en `127.0.0.1`.
- Si la IP llega por DHCP, usa `listen 443 ssl;` sin IP fija. Con `listen <ip>:443` nginx falla al arrancar si la interfaz todavía no tiene dirección (`bind() ... 99: Cannot assign requested address`).
- Reserva la IP en el router y verifica con `nginx -t` antes de cada `systemctl reload nginx`.
