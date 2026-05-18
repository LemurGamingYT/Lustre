# Lustre
A small command line tool for cleaning up your python code

## Intended features
- [x] Converting abstract classes to use `typing.Protocol` instead if applicable
- [x] Using `contextlib.suppress` instead of a `try ... except error: pass`
- [ ] Using itertools methods when able to
- [ ] Using list comprehensions when applicable (such as initialising a list)
- [x] Removing temporary variables right before returning (i.e. returning a variable that has just been created)
- [x] If a function has a lot of arguments, suggest using a dataclass instead
- [ ] Instead of using manual file manipulation (e.g. `os.path.join()`, `open()`, `os.listdir`, etc.), suggest using `pathlib.Path`
- [ ] Give f-string formatting hints (and using f-string in general)
- [ ] Use a generator
- [ ] Use the walrus (`:=`) operator where possible to avoid recalculating things
- [ ] Use builtin functions
  - [x] `sum()`
  - [ ] `filter()`
  - [ ] `map()`
  - [ ] `max()` and `min()`
  - [ ] `any()` and `all()`
  - [ ] `range()`
  - [x] `enumerate()`
  - [ ] `zip()`
