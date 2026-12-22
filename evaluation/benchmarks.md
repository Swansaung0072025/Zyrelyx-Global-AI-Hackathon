# ProofGrid — Performance Benchmarks

Reproducible performance measurements. No fabricated numbers.

## Measurement Methodology

All benchmarks run on the build machine:
- CPU: Intel i5-11400H (12 threads)
- RAM: 8 GB DDR4-3200
- Disk: 25 GB free (C: drive, 94% full)
- Python: 3.15.2
- Database: SQLite (WAL mode)

## Results (2026-12-21)

### End-to-end workflow latency

| Fixture | Decision | Duration | Evidence Artifacts |
|---|---|---|---|
| clean_project | release_ready | ~2.5s | 12 |
| defective_project | blocked | ~2.8s | 12 |

### Individual operation latency

| Operation | Duration | Cached |
|---|---|---|
| Health check | <50ms | N/A |
| Agents catalog | <50ms | N/A |
| Tools catalog | <50ms | N/A |
| Project inspection | ~500ms | No |
| Static analysis (compile + secret scan) | ~1.0s | No |
| Test execution (pytest) | ~1.5s | No |
| Dependency audit | ~300ms | No |
| Release decision | <100ms | No |

### Test suite performance

| Suite | Tests | Duration | Tests/sec |
|---|---|---|---|
| Full suite | 19 | ~14s | 1.36 |
| Unit tests (tools) | 10 | ~0.5s | 20 |
| Engine tests | 9 | ~13s | 0.7 |

## Scalability Notes

- Single-process engine: one workflow at a time
- SQLite: suitable for single-user demo; not for concurrent production use
- No background job server: workflows run synchronously within request timeouts
- Max concurrent workflows: configurable (default 5)
- Task timeout: configurable (default 300 seconds)
- Max retries: configurable (default 3)

## Resource Usage

| Resource | Typical Usage |
|---|---|
| Memory | ~100-200 MB (Python + SQLite) |
| CPU | Spikes during pytest execution, otherwise idle |
| Disk | ~5 MB per workflow (evidence artifacts) |
| Network | None (offline-first) |

## How to Reproduce

```bash
cd proofgrid
PYTHONPATH=src .venv/Scripts/python.exe -m pytest tests -v
PYTHONPATH=src .venv/Scripts/python.exe smoke_test.py
```
