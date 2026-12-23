# Reference build: transition intake

This is `sample-data/intake-app` with the reference Product Slice built in. The live QA eval verifies it. It is one acceptable build, not the only one. The new parts are off until `SMART_INTAKE=on`.

```bash
python3 -m unittest discover -s tests -t .
```
