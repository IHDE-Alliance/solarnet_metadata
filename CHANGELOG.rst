This project uses `semantic versioning <https://semver.org>`_. 

Latest
======
* Sidebar Navigation Improvements:
    * Expand sidebar sub-headings across all pages by setting `sidebar_collapse` to `False` in `docs/conf.py`. Per-section depth is controlled by `:maxdepth:` in `docs/index.rst`.
    * Keep the left sidebar's scroll position when navigating between pages, using the new `docs/_static/sidebar_scroll.js` (registered via `html_js_files` in `docs/conf.py`). Position is stored in `sessionStorage`, so it persists per tab.
    * Add `30vh` of padding below the Quick Search box in `docs/_static/custom.css` so the sidebar can scroll the search box higher on screen.
* Keyword Deprecation & Validation Improvements:
    * Section 19 keyword table now includes Deprecated, Data Type, and Valid Values columns, reordered for readability. The keyword count is generated from the schema at build time.
    * Schema: added a deprecated flag and marked the `CROTAia` keyword as deprecated.
    * Validation: deprecated keywords are reported by `validate_header`. Valid-value checks now also apply to parameterized keywords (e.g., `CROTA1`).
    * Validation: added a `get_keyword_info` helper for schema lookup, passed through to the validators as an optional parameter.
* Dependency, Code Style, and Testing Updates:
    * Removed version pins from the ``docs``, ``test``, and ``style`` extras in ``pyproject.toml``, and removed the lower bounds on the runtime ``astropy`` and ``pyyaml`` dependencies.
    * Switched code style checks from ``black`` and ``flake8`` to ``ruff``. Lint and format settings are configured in ``pyproject.toml``, and the codestyle workflow now runs ``ruff check`` and ``ruff format --check``.
    * Enabled doctests for the user guide. ``pycon`` examples in ``docs/user-guide`` are now run by ``pytest`` with ``pytest-doctestplus``, and the testing workflow runs ``pytest solarnet_metadata docs``.
* Validation Fix:
    * ``validate_fits_keyword_data_type`` now reports non-integer numbers (e.g., ``0.5``) for ``int`` keywords instead of silently truncating them to ``0``. Integer values are still accepted for ``float`` keywords.

3.3.2
======
* Dropped support for Python 3.10 (end-of-life); the minimum supported version is now Python 3.11. Added support and CI testing for Python 3.14.
* Removed the ``astropy==6.1.*`` and ``numpy<2.4`` pins; the package now requires ``astropy>=7.0``.
* Updated CI workflows, Read the Docs configuration, and development dependency pins to current releases.

3.3.1
=====
* Extended Level P (Appendix 9) to include "pseudo-components" to allow specification of non-parameter values such as estimated parameter errors, flags, etc., with a default pseudo-component definition for the chi square values (for backwards compatibility).
* Made inclusion of chi square values in the data cube optional
* Emphasised that the format is not only for results of chi square minisation
* Added XCEN/YCEN/FOVX/FOVY/CROTA to the YAML schema (and took away the `a` suffix for `CROTA`)
 
3.3.0
=====
* Added Section 11.1 on Virtual Observatory (VO) publication of data sets and an example resource descriptor file.
* Added ``CBBMINia``, ``CBBMAXia``, ``CSPMINia``, ``CSPMAXia`` and ``CROTAa``
* Added ``TOT_DUR``
* Added new optional keyword ``SCI_SW`` for recomended analysis software package.

3.2.4
=====

* Fixed FITS card length validation to correctly handle keywords without comments. Previously, the validator incorrectly assumed all keywords had comments and added ``/`` separator when calculating card length, causing false positives for valid 80-character cards without comments.
* Fixed FITS card length validation to properly account for quotes around string values. The validator now adds quotes to string values when constructing the card representation, matching the actual FITS format and ensuring accurate length calculations.
* Updated CI workflow to upload test results to Codecov using ``codecov/test-results-action@v1`` for improved test reporting and coverage tracking.
* Clarified requirement for the ``EXTEND`` keyword in the primary header. The presence of ``EXTEND`` with a value of ``T`` indicates that the FITS file may contain conforming extensions, but its absence does not necessarily imply that the file does not contain extensions. This keyword is advisory and should only appear in the primary header.
* Updated footnotes references in documentation to use bolded and superscripted format for better readability.

3.2.3
=====

* Addresses NumPy compatibility issues with Astropy 6.1.Z by adding a NumPy version constraint to prevent installation of NumPy 2.4.Z and later, which deprecate functionality required by Astropy. This ensures the package remains compatible with Python 3.10.

3.2.2
=====

* Added Python package structure with validation and schema functionality:
    * New ``solarnet_metadata.schema`` module with ``SOLARNETSchema`` class for attribute schema handling
    * New ``solarnet_metadata.validation`` module for FITS header validation against SOLARNET requirements
    * Comprehensive YAML schema definition for all SOLARNET metadata attributes
* Added CI/CD GitHub Actions workflows:
    * Codestyle and linting (``black``, ``flake8``)
    * Documentation building
    * Cross-platform testing with multiple Python versions
* Improved documentation:
    * Reorganized structure with API, User, and Developer guides
    * Enhanced navigation and styling
* Added build configuration with ``pyproject.toml`` for modern Python packaging
* Added pre-commit configuration for code quality
* Converted Section 19 Keyword List generation. 
    * Added "Required" column to keyword listing in Section 19
    * Previously, this keyword list was generated using a CSV file and some python code to generate the "Section Reference" list. 
    * This CSV file has been replaced with the larger "schema" YAML file, which contains a larger set of metadata about each keyword. The Python code for generating the keyword list in Section 19 has been updated to read from this schema file.
    * Future updates to add or remove keywords should be done in the schema file. `solarnet_metadata/data/SOLARNET_attr_schema.yaml`

3.1.0 (2025-06-25)
==================

* Add wide and sticky nav bar (#24)
* Add Zenodo References for citation attribution (#20)
* Parent extensions (PARENTXT), external extensions, Type P data exemption - use PARENTXT (#23)
* Explain that PARENTXT can refer to non-FITS files (no extension name) (#27)
* Auto-Generate Section References for Part C. / Section 19. (#28)
* Add Development & Version Guidelines (#36)

3.0.0 (2025-02-04)
==================

* Conversion of the SOLARNET metadata standard from its original word file format into a repository to enable issue tracking and version control. This release preserves the original content as written by Stein Haugan and Terje Fredvik.
* Updated License to CC BY 4.0 (#16)
* Added issue templates (#7, #10)
* Added text of the original word file for the Solarnet recommendations (#5)
