# Working on pytrnsys

For setup and managing requirements, see "Installation from source / Developer installation" in `README.md`.

Follow "Code style and design" in `README.md`.

How pytrnsys works for users (`run.config` commands such as `deck` and `variation`, the ddck structure, local and
global variables): https://github.com/SPF-OST/pytrnsys_doc, `guide/`. It was last updated in early 2025: where it
disagrees with the code, the code wins, and suggest an update to the docs.

The ddck library in `data/ddcks/` is obsolete: it has moved to pytrnsys_gui
(https://github.com/SPF-OST/pytrnsys_gui, `data/ddck/`). Don't fix or extend ddcks there; change them in
pytrnsys_gui's library. The DLLs in `data/ddcks/dlls/` are still in use: the installation steps in `README.md`
copy them into TRNSYS.
