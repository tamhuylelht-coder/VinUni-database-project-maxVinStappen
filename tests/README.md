# tests/

Web, permission and browser tests, one folder per member. SQL rule tests are in `db/tests/`.

`tests/tam` runs against the started website and changes no data:

```sh
pip install pytest requests
DEMO_PASSWORD="your-demo-password" python -m pytest tests/tam
```

All commands and results are in [docs/test_results.md](../docs/test_results.md).
