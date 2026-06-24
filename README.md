# Vue Element Admin Agent

Python agent skeleton for generating a Dockerfile, deploying a Vue project,
running health checks and tests, and performing bounded diagnosis and repair.

## Current status

This repository currently contains interfaces and placeholders only. Docker
execution and business logic are intentionally not implemented yet.

## Architectural boundary

The initial `ReadmeAnalyzer` and `DockerfileGenerator` stage may use only the
provided README content. It must not inspect `package.json`, `vue.config.js`,
environment files, source code, or tests. Diagnostic file access is reserved
for a later stage after build, container, health-check, or test failure.

## Planned CLI

```bash
python main.py --readme ./README.md --repo-path ./vue-element-admin
```
