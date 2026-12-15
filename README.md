
# pytrnsys: The python TRNSYS tool kit
 
[![Coverage Status](https://coveralls.io/repos/github/SPF-OST/pytrnsys/badge.svg?branch=master)](https://coveralls.io/github/SPF-OST/pytrnsys?branch=master)

The pytrnsys package provides a complete framework to run and process, plot and report 
TRNSYS simulations. It is designed to give researchers a fast,
fully automatized and easily reproducible way to execute and share TRNSYS simulations by the use of a single short
configuration file. In addition, a large variety of commands is accessible
to post-process simulation results in one shot.

## Documentation

The documentation can be found on [pytrnsys.readthedocs.io](https://pytrnsys.readthedocs.io).

## Installation

If you want to use pytrnsys, follow the "User installation". If you want to
develop the code, follow the "Installation from source / Developer installation".
The commands are for a Windows environment and very similar for Linux.

### User installation

#### Prerequisites

##### Required

1. [Python 3.12](https://www.python.org/ftp/python/3.12.2/python-3.12.2-amd64.exe)
2. [Git](https://git-scm.com/downloads)

#### Getting started

1. Open a command prompt (e.g. by hitting the Windows-key, then typing "cmd" 
   into the search box and hitting enter). The following commands should be entered
   into the command prompt just opened.

2. Navigate to the directory which should contain the `pytrnsys` directory:
    ```commandline
    cd [your-directory]
    ```
   Replace `[your-directory]` (including the brackets []) with your directory of choice:
   if your directory is called `foo` then `pytrnsys` will be installed to `foo\pytrnsys`.

3. Create a virtual environment:
    ```commandline
    py -3.12 -m venv pytrnsys
    ```
4. Activate it:
    ```commandline
    pytrnsys\Scripts\activate
    ```
5. Install the `wheel` package:
    ```commandline
    pip install wheel
    ```

6. Install `pytrnsys` and its requirements:
    ```commandline
    pip install git+https://github.com/SPF-OST/pytrnsys -r https://raw.githubusercontent.com/SPF-OST/pytrnsys/master/requirements/release-3rd-party.txt
    ```
You can now close the command prompt opened in the first step.

pytrnsys can now be used from a python editor of your choice within the virtual environment you created.

Several original types are delivered with pytrnsys. For those you'll manually need to copy the dll-files from:

    pytrnsys\pytrnsys_data\ddcks\dlls
    
to the respective folder of your TRNSYS installation::

    ...\UserLib\ReleaseDLLs

### Installation from source / Developer installation

#### Prerequisites

##### Required

1. [Python 3.12](https://www.python.org/ftp/python/3.12.2/python-3.12.2-amd64.exe)
2. A local clone of the following GIT repository:
    `https://github.com/SPF-OST/pytrnsys.git`

##### Recommended
* [PyCharm Community IDE](https://www.jetbrains.com/pycharm/download/)

#### Getting started

All the following commands should be run from the `pytrnsys` directory. The commands
specified are for a Windows environment. They are very similar for Linux.

1. Create a virtual environment:
    ```commandline
    py -3.12 -m venv venv
    ```
2. Activate it:
    ```commandline
    venv\Scripts\activate
    ```
3. Install the requirements:
    ```commandline
    pip install wheel
    pip install -r requirements\dev.txt
    ```
   
Several original types are delivered with pytrnsys. For those you'll manually need to copy the dll-files from:

    pytrnsys\data\ddcks\dlls
    
to the respective folder of your TRNSYS installation::

    ...\UserLib\ReleaseDLLs

And you're ready to go!
    
Beware that `pytrnsys` can only be run from within the virtual environment you created in 
step 1, i.e., whenever you open a new console window from which you want to run it you 
first need to active the environment (step 2. above).

#### Managing requirements

After changing an `.in` file in `requirements`, recompile the `.txt` files from within the virtual environment:
```commandline
pip-compile-multi --use-cache --backtracking --uv --no-upgrade -d .\requirements\
```
Without `--no-upgrade`, all pinned versions are upgraded to the latest ones.

Write editable requirements in the `.in` files without an `#egg=` suffix (e.g. `-e file:.`): with the suffix,
`pip-compile-multi` compiles them into non-editable ones.

#### Static checks and unit tests

Run `black`, `pylint` and `mypy` only through `devTools.py`, as CI does, not directly or on single files: their
settings, e.g. black's line length, are only set there.

Show all options:
```commandline
python .\dev-tools\devTools.py --help
```

Format code with `black`:
```commandline
python .\dev-tools\devTools.py --black=""
```

Run the static checks (`black`, `pylint` and `mypy`) and the unit tests:
```commandline
python .\dev-tools\devTools.py -s -u
```

The unit tests leave untracked output files, e.g. under `tests\pytrnsys\ddck\names_in_projects\*\actual\`. To list
them, run `git clean -nd -- tests`.

#### Code style and design

These rules apply to code you write or rewrite. Don't restyle existing code just for their sake.

1. Import modules, not names, with `import a.b.c as _c`, or relatively with `from . import c as _c` within the same
   package; not with `from a.b import c`. This applies to third-party packages too (e.g. `import numpy as _np`).
   Many older modules still import otherwise: don't copy it.
2. Extract a block into a named helper function when its name says what the block does more clearly than the code,
   even if it's called only once, so that the caller reads as a sequence of steps at one level of abstraction. Don't
   extract a line or two whose name would only restate the code.
3. Give a call its own line, with its result in a variable named for what it is, rather than passing the result
   straight into another call (e.g. `send(format(report))`). Combining results in one expression
   (`isGiven(a) or isGiven(b)`) is fine.
4. Group a function's lines into blocks separated by blank lines, one block per step. A block of more than about 5
   lines is a candidate for a helper function (2).
5. Name booleans (variables, parameters, and functions returning one) with a prefix such as `is`, `has`, `can` or
   `shall`, e.g. `isGlobal`, not `global_`.
6. Name things in the vocabulary of the domain (TRNSYS, ddcks, ...) or of a standard the code implements, rather than
   inventing names.
7. Where a word has two meanings, qualify both, at least where both meet, e.g. a Python `type` and a TRNSYS Type.
8. Comment only what the code can't say, such as a surprise or a tricky edge case. Where a better name or a helper
   function would say it, use that instead.
9. Define each piece of knowledge once, in the narrowest scope that all of its users share (a function, a class, a
   module), e.g. a mapping that two modules need in the one they both build on, not copied into each. Other code uses
   that knowledge through its owner's interface, not by reaching into the owner's internals. Code that merely looks
   alike isn't the same knowledge: don't merge it.
10. Prefer spelling out a mapping in code, as calls or `if`s, over a data constant that drives the code.
11. Never fail silently: where a value isn't what the code can handle, raise or report it, rather than pass it on, skip
    it or fall back to a default. A fallback that is the intended behaviour is fine.
12. Keep layers apart, each with one concern, e.g. the domain model (data and its rules), the logic on it
    (computations, exports, persistence), and the UI that shows and edits it. A lower layer doesn't depend on a higher
    one: the logic works on the model, not on widgets, and the model knows nothing of the UI framework.


## About

This code was not initially developed with the intention to be shared with others outside our institute SPF,
but after realizing that it could help the community to have a better workflow with TRNSYS, we decided to share it.

#### Current developers: 
- Damian Birchler
- Alex Hobé

All current developers are based at the Institute for Solar Technology (SPF) at the Eastern Switzerland University of 
Applied Sciences (OST) in Rapperswil.

## Acknowledgements
 
A first version of this package was created in 2013 and since then it has evolved considerably. 
We would like to thank the Swiss Federal Office Of Energy (SFOE) 
who supported many projects related to simulations of renewable energy systems within which this code has been developed. 
We would also like to thank the European Union’s Horizon 2020 research and innovation programme
for the funding received in TRI-HP under the Grant Agreement No. 81488. 
The grant allowed us to invest in, among other thing, making the code more usable for users outside SPF.  
