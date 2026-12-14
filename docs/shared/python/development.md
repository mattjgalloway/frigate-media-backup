# Python development

## Match the runtime

Check the supported Python versions in package metadata, CI and the deployment environment. Use the project’s virtual environment and dependency manager. For pip projects, run `python -m pip` with the intended interpreter. If an import works locally but fails in CI, compare `sys.executable`, the imported module’s `__file__` and the working directory. An editable install or a source directory on the import path can hide a missing package or resource.

Keep runtime dependencies separate from development tools. Preserve the repository’s pinning and formatting conventions. Check native libraries, device permissions and external executables on the target system. A successful package install only establishes the Python side of that setup.

## Isolate external effects

- Trace what happens at import time before loading a module in a test. Keep parsing and state transitions callable without starting a worker, opening a device or connecting to a service. For a script with top-level side effects, compile it without importing it when checking syntax.
- Exercise the real configuration loader with a synthetic example. Cover missing fields, invalid combinations and boundary values. Keep local settings and secrets out of fixtures, logs and exception messages.
- Substitute the smallest external boundary. Patch a name where the code looks it up, restore patches after the test and keep the real validation and state transitions in the path. For subprocesses, check the argument list, quoted values, launch failure, exit status and cleanup without running the external command.

## Exercise workers and retries

Use a controlled clock or completion signal to drive timeouts and retries. Deliver a late result after cancellation or replacement and check which operation owns the visible state. Fail one queued item and verify what happens to the next.

For persistent work, use an isolated temporary store. Complete one destination, fail another, then recreate the worker from disk. Check which work is retried, whether completed effects are repeated and when temporary data is removed. Include a failure while saving the completion record.

## Verify the change

Use the project’s documented lint and test commands from the expected working directory. Confirm that discovery collected the intended tests and inspect skips. Report the interpreter, commands and results. Separate syntax checks, tests with substitutes and checks on the deployed service or physical device.
