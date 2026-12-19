## Fixed

- `tcw migrate` judges the manifest entry that places a project a migrated relative names by TCW 4's rules (`_decide` in `tcw/migrate/family.py`). An entry whose folder holds another project, or files that are none, or whose path names the home folder of nobody, is B5. An entry of another project's manifest that the search disagrees with is B20. Either stops the run only where TCW 4 will follow that link from the active project, or the conversion needs the project. It took the folder before, and TCW 4 refused the result (TCW-261).
