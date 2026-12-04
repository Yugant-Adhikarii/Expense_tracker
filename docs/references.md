# References and Acknowledgements

## Language and libraries
- Python 3 (written and tested with Python 3.13; requires Python 3.10 or newer to run the automated checks).
- **Standard library only.** No third-party packages are used. Modules used: `json`, `os`, `re`, `copy`, `datetime`.

## Learning resources and references
*(Complete the access dates yourself, and add any lecture slides, practicals or websites you actually used.)*

- MITRE (n.d.) *Common Weakness Enumeration*. Available at: https://cwe.mitre.org/ (Accessed: *add date*). Used for naming the weaknesses (CWE-20, 22, 59, 150, 400, 502, 732) in the risk register in `docs/security.md`.
- Python Software Foundation (n.d.) *The Python Standard Library*. Available at: https://docs.python.org/3/library/ (Accessed: *add date*). Used for `json`, `os` (file flags and `os.replace`), `re` and `datetime`.
- Principles of Programming module materials (UFCFHS-30-1): *list the lectures and practicals you used*.

## External code
No external code was copied into this project. *(Check this is true for your own submission; if you used any code from a website or book, name it here with its source.)*

## Use of AI tools
*(The assessment brief requires permitted AI use to be acknowledged. Check the module's rules on what is permitted, and edit this section so that it is an accurate account of what you did.)*

Claude (Anthropic) was used as an AI assistant during this project. It was used to:
- Suggest the project plan and the order of work (the roadmap flowchart).
- Draft the requirements, design decisions and pseudocode in `docs/design.md`.
- Write the first version of the source code in `src/`.
- Write the automated checks in `tests/`, the test cases in `docs/testing.md`, and the first draft of `docs/security.md`.
- Review the storage code for weaknesses; this found the four issues listed in `docs/security.md` section 3.

What I did myself: *(write this in your own words. For example: reading and understanding every file, running the manual test cases and recording the results, deciding the project scope with my tutor, running and checking the security tests, and rewriting the evaluation sections.)*

I can explain how every part of the program works. *(Only keep this sentence once it is true.)*
