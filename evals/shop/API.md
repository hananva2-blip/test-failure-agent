# Shop API

| Request | Result |
|---|---|
| `POST /users` with `name` | 201. Returns 409 when the name is taken, 400 when `name` is missing |
| `GET /products?search=text` | 200. A list of products. The search ignores upper and lower case |
| `POST /cart/total` with `prices` | 200. `total` with a 10% discount for carts of 100 or more |
| `POST /orders` | 202 with the order `id`. The order is prepared in the background, usually in less than a second |
| `GET /orders/<id>` | 200. `status` is `preparing` or `ready` |
| `POST /payments` with `amount` | 200 when the payment service accepts. 502 when the service does not answer |

The payment service address comes from `PAYMENT_URL`.
