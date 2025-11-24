# Compatibility Fix: Conditional DB Warmup

This change prevents a hardcoded MySQL connection from being attempted on startup in non-MySQL environments.

Usage:

bash setup.sh
bash run.sh
bash test.sh

Enable warmup:
export ENABLE_DB_WARMUP=1

Behavior:
- Warmup runs only if DATABASES['default']['ENGINE'] contains 'mysql' and the flag is enabled.
- Failures during warmup are logged and do not abort startup.
