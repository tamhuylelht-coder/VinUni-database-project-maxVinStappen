# db/tests/

Tests T1 to T19 of the league rules, on a temporary MySQL container. Docker must be running.

```sh
pip install pytest mysql-connector-python
python -m pytest db/tests
```

The results are in [docs/test_results.md](../../docs/test_results.md).
