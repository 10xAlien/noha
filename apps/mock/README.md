# Local UI simulation

Run `make mock` after `make setup`. Visit [the REST reference](http://127.0.0.1:8787/docs) and connect the web client to `/ws`. Run `.venv/bin/pytest apps/mock` for the event tour. The loopback process shares one simulated session across tabs. Restart it to reset. Never send it real user information.

The signal is synthetic. Enroll with the sources from `GET /sources`. Challenge results are scripted based on the selected mock subject. Try the payment, impostor and headset-removal controls using `make dev`. The server has no credentials, balance mutations or blockchain access. All scenarios and responses are fixtures.
