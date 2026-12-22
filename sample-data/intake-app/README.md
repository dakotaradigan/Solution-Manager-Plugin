# Sample app: transition intake

A tiny, runnable Python app (standard library only) for trying the Engineer lane of Agentic-PM: `/agentic-pm:develop` and `/agentic-pm:qa`.

It holds the start of a transition-request intake service. Today it creates a request with **one** account, with no validation, no file parsing and no receipt. The reference Product Slice (`evals/expected/transition-intake/product-slice.md`) asks for more.

```
intake/
  requests.py         TransitionRequest, Account, create_request (one account, no checks)
  notify.py           send_email: writes to an in-memory OUTBOX
  security_master.py  The symbols the firm can map
tests/
  test_requests.py
```

Run the tests:

```bash
python3 -m unittest discover -s tests -t .
```

HTTP endpoints are out of scope for this sample. Build the slice's interfaces as Python functions in `intake/`.
