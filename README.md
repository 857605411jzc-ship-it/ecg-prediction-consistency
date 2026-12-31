# ECG prediction consistency checks

Python and R tools for testing whether the same electrocardiogram receives the same score and threshold decision when it is processed alone or alongside other recordings.

## Quick start

Download and extract the repository ZIP. In its top directory, run these commands with Python 3.10 or newer and assertions enabled. The first command restores 95 files in a new directory and verifies their contents before writing.

~~~sh
python -B -S unpack.py
cd ecg-consistency
python -B -S verify_package.py
python -B -S acceptance/test_acceptance.py -v
python -B -S repositories/verify_sources.py
~~~

The synthetic checks require no patient data, model weights or network connection. See RUNBOOK.md for the analyses, METHODS.md for definitions and NOTICE.md for upstream licences and access requirements. All clinical use requires independent local validation.

## Contents

The plain-text distribution in [unpack.py](unpack.py) includes source code, computational settings, dependencies, source revision identifiers, synthetic checks and file checksums. It excludes patient data, clinical outputs, waveforms, credentials and model weights. The MIT licence applies only to the original software.

SHA-256 of `unpack.py` with LF line endings

    e4d693667251863907b9a0c83d94317858b3d612f572f2e5f59e4af18b24fc5e
