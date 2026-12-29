import logging
import numbers
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml
from astropy.io import fits

from solarnet_metadata.schema import SOLARNETSchema
from solarnet_metadata.util import DATA_TYPE_MAP

logger = logging.getLogger(__name__)

KNOWN_INSTRUMENTS_FILE = Path(__file__).parent / "data" / "known_instruments.yaml"
CONTEXT_KEYWORDS = ("MISSION", "OBSRVTRY", "TELESCOP", "INSTRUME")

__all__ = [
    "validate_file",
    "validate_header",
    "check_obs_hdu",
    "get_keyword_info",
    "validate_fits_keyword_value_comment",
    "validate_fits_keyword_data_type",
]


def _load_known_instruments() -> dict:
    with open(KNOWN_INSTRUMENTS_FILE, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _non_blank(values: dict) -> dict:
    """
    Returns a dictionary containing only the non-blank values for the specified CONTEXT_KEYWORDS, forced to uppercase.

    Parameters
    ----------
    values : dict
        A dictionary containing keyword-value pairs, typically from a FITS header.

    Returns
    -------
    dict
        A dictionary containing only the non-blank values for the specified CONTEXT_KEYWORDS.

    """
    return {
        kw: str(values[kw]).strip().upper()
        for kw in CONTEXT_KEYWORDS
        if values.get(kw) is not None and str(values[kw]).strip()
    }


def validate_file(
    file_path: Path,
    warn_empty_keyword: bool = False,
    warn_no_comment: bool = False,
    warn_data_type: bool = False,
    warn_missing_optional: bool = False,
    schema: Optional[SOLARNETSchema] = None,
) -> List[str]:
    """
    Validates a FITS file against the SOLARNET schema requirements.

    This function performs multiple validation checks:
    1. Verifies all required keywords are present based on HDU type
    2. Checks for pattern-based keywords when specified in the schema
    3. Validates each keyword, value, and comment according to FITS standards
    4. Optionally validates data types against the schema specifications

    Parameters
    ----------
    file_path : Path
        The path to the FITS file to validate.
    warn_empty_keyword : bool, default False
        Whether to report warnings for empty keywords.
    warn_no_comment : bool, default False
        Whether to report warnings for keywords missing comments.
    warn_data_type : bool, default False
        Whether to validate and report warnings about incorrect data types.
    warn_missing_optional : bool, default False
        Whether to report warnings for optional keywords that aren't included.
    schema : Optional[SOLARNETSchema], default None
        The schema to validate against. If None, the default SOLARNET schema is used.

    Returns
    -------
    validation_findings : List[str]
        A list of validation issues found; empty if the file is valid.
    """
    file_findings = []

    # Check if Custom Schema is provided
    if schema is None or not isinstance(schema, SOLARNETSchema):
        # Use the default schema
        schema = SOLARNETSchema()

    # Open the FITS file and get the header
    with fits.open(file_path) as hdul:
        primary_header = hdul[0].header

        # Validate primary header
        primary_findings = validate_header(
            primary_header,
            is_primary=True,
            warn_empty_keyword=warn_empty_keyword,
            warn_no_comment=warn_no_comment,
            warn_data_type=warn_data_type,
            warn_missing_optional=warn_missing_optional,
            schema=schema,
        )
        for finding in primary_findings:
            file_findings.append(f"Primary Header: {finding}")

        # Validate any additional observation headers
        for i in range(1, len(hdul)):
            findings = validate_header(
                hdul[i].header,
                is_primary=False,
                is_obs=True,
                warn_empty_keyword=warn_empty_keyword,
                warn_no_comment=warn_no_comment,
                warn_data_type=warn_data_type,
                warn_missing_optional=warn_missing_optional,
                schema=schema,
            )
            for finding in findings:
                file_findings.append(f"Observation Header {i}: {finding}")

    # Combine findings from both headers
    return file_findings


def get_keyword_info(schema: SOLARNETSchema, keyword: str) -> Optional[Dict[str, Any]]:
    """
    Look up the schema information for a FITS keyword.

    The lookup is performed in two steps:

    1. An exact match on ``keyword`` in the schema's ``attribute_key`` section.
    2. If there is no exact match, each ``attribute_key`` entry that defines a
       ``pattern`` is tested in turn using ``re.fullmatch``. The first entry whose
       pattern matches the entire keyword is returned.

    The pattern step allows indexed keywords (for example ``NAXIS1`` or ``CROTA2``)
    to share the schema entry of their template keyword (``NAXISn`` or ``CROTAn``).

    Parameters
    ----------
    schema : SOLARNETSchema
        The schema to search for keyword information.
    keyword : str
        The FITS keyword to look up. Matching is case-sensitive, so the keyword
        should be uppercase as it appears in the FITS header.

    Returns
    -------
    keyword_info : Optional[Dict[str, Any]]
        The schema entry for the keyword, or the entry of the first pattern that
        matches it. ``None`` if neither an exact nor a pattern match is found.

    Notes
    -----
    Pattern entries are checked in the order they appear in the schema's
    ``attribute_key`` mapping, so if more than one pattern matches a keyword,
    the earlier entry is returned. Entries without a ``pattern`` are skipped
    during the pattern search.
    """
    keyword_info = schema.attribute_key.get(keyword)
    if keyword_info is None:
        for info in schema.attribute_key.values():
            pattern = info.get("pattern")
            if pattern and re.fullmatch(pattern, keyword):
                return info
    return keyword_info


def validate_header(
    header: fits.Header,
    is_primary: bool = False,
    is_obs: bool = False,
    warn_empty_keyword: bool = False,
    warn_no_comment: bool = False,
    warn_data_type: bool = False,
    warn_missing_optional: bool = False,
    warn_known_instrument: bool = False,
    schema: Optional[SOLARNETSchema] = None,
) -> List[str]:
    """
    Validates a FITS header against the SOLARNET schema requirements.

    This function performs multiple validation checks:
    1. Verifies all required keywords are present based on HDU type
    2. Checks for pattern-based keywords when specified in the schema
    3. Validates each keyword, value, and comment according to FITS standards
    4. Optionally validates data types against the schema specifications

    Parameters
    ----------
    header : fits.Header
        The FITS header to validate.
    is_primary : bool, default False
        Whether this header belongs to a primary HDU, affecting which keywords are required.
    is_obs : bool, default False
        Whether this header belongs to an observation HDU, affecting which keywords are required.
    warn_empty_keyword : bool, default False
        Whether to report warnings for empty keywords.
    warn_no_comment : bool, default False
        Whether to report warnings for keywords missing comments.
    warn_data_type : bool, default False
        Whether to validate and report warnings about incorrect data types.
    warn_missing_optional : bool, default False
        Whether to report warnings for optional keywords that aren't included.
    warn_known_instrument : bool, default False
        Whether to report warnings if the instrument is not in the known instruments list.
    schema : Optional[SOLARNETSchema], default None
        The schema to validate against. If None, the default SOLARNET schema is used.

    Returns
    -------
    validation_findings : List[str]
        A list of validation issues found; empty if the header is valid.
    """
    # Check if Custom Schema is provided
    if schema is None or not isinstance(schema, SOLARNETSchema):
        # Use the default schema
        schema = SOLARNETSchema()

    # Initialize Empty List for Validation Findings
    validation_findings = []

    # Check Special Keyword for `OBS_HDU` which is an int, 0 or 1
    is_obs, obs_findings = check_obs_hdu(header, is_obs)
    validation_findings.extend(obs_findings)

    # Optionally, check if the CONTEXT_KEYWORDS match a known instrument in the known instruments list
    if warn_known_instrument:
        validation_findings.extend(check_instrument(header))

    # Get subset of Required Attributes
    required_attributes = schema.get_required_keywords(primary=is_primary, obs=is_obs)
    # Verify that all Required Attributes are present
    for keyword, info in required_attributes.items():
        if keyword not in header:
            # Check if there is a pattern match
            if pattern := info.get("pattern", None):
                found_match = False
                # See if anything in header matches the pattern
                for header_key in header.keys():
                    res = re.fullmatch(pattern, header_key)
                    if res:
                        # There was a match!
                        found_match = True
                        break
                if not found_match:
                    validation_findings.append(
                        f"Missing Required Attribute: {keyword}. No pattern match for {keyword} with pattern {pattern}"
                    )
            else:
                validation_findings.append(f"Missing Required Attribute: {keyword}")

    # Optionally Warn if Optional Attributes are missing
    if warn_missing_optional:
        optional_attributes = schema.get_optional_keywords()
        for keyword, info in optional_attributes.items():
            if keyword not in header:
                # Check if there is a pattern match
                if pattern := info.get("pattern", None):
                    found_match = False
                    # See if anything in header matches the pattern
                    for header_key in header.keys():
                        res = re.fullmatch(pattern, header_key)
                        if res:
                            # There was a match!
                            found_match = True
                            break
                    if not found_match:
                        validation_findings.append(
                            f"Missing Optional Attribute: {keyword}. No pattern match for {keyword} with pattern {pattern}"
                        )
                else:
                    validation_findings.append(f"Missing Optional Attribute: {keyword}")

    # Validate all of the existing keywords in the header
    for keyword, value, comment in header.cards:
        # Get Keyword Info from Schema, if available
        keyword_info = get_keyword_info(schema, keyword)

        # Check for Deprecation of the Keyword
        if keyword_info and keyword_info.get("deprecated") is True:
            validation_findings.append(f"Deprecated keyword present: {keyword}")

        # Validate each keyword, value, comment set
        findings = validate_fits_keyword_value_comment(
            keyword,
            value,
            comment,
            warn_empty_keyword=warn_empty_keyword,
            warn_no_comment=warn_no_comment,
            schema=schema,
            keyword_info=keyword_info,
        )
        validation_findings.extend(findings)

        # Validate Date Type
        if warn_data_type and keyword and keyword.strip() != "":
            # check the data type of the keyword
            findings = validate_fits_keyword_data_type(
                keyword=keyword,
                value=value,
                schema=schema,
                keyword_info=keyword_info,
            )
            validation_findings.extend(findings)

    return validation_findings


def check_obs_hdu(header: fits.Header, is_obs: bool = False) -> Tuple[bool, List[str]]:
    """
    Check and validate the OBS_HDU keyword in a FITS header.

    This function validates whether a header contains a properly formatted OBS_HDU
    keyword (with value 0 or 1) and reconciles any discrepancies between the header
    value and the provided is_obs parameter.

    Parameters
    ----------
    header : fits.Header
        The FITS header to check for OBS_HDU keyword.
    is_obs : bool, default False
        Initial assumption about whether this is an observation HDU.

    Returns
    -------
    is_obs : bool
        The resolved observation HDU status, potentially modified based on the
        header's OBS_HDU value.
    validation_findings : List[str]
        A list of validation issues found; empty if OBS_HDU is valid.

    Notes
    -----
    If there are discrepancies between the provided is_obs parameter and the
    header's OBS_HDU value, this function will override is_obs to match the
    header and log appropriate warnings.
    """
    validation_findings = []
    if "OBS_HDU" in header:
        if header["OBS_HDU"] not in [0, 1]:
            validation_findings.append(
                f"Invalid OBS_HDU value: {header['OBS_HDU']}. Must be 0 or 1."
            )
            is_obs = False
        if header["OBS_HDU"] == 1 and not is_obs:
            logger.warning(
                "Keyword `OBS_HDU` is set to 1, but `is_obs` given as False. Overriding `is_obs` to True. If this is not the desired behavior, please check the header `OBS_HDU`."
            )
            is_obs = True
        elif header["OBS_HDU"] == 0 and is_obs:
            logger.warning(
                "Keyword `OBS_HDU` is set to 0, but `is_obs` given as True. Overriding `is_obs` to False. If this is not the desired behavior, please check the header `OBS_HDU`."
            )
            is_obs = False
    elif "OBS_HDU" not in header and is_obs:
        logger.warning(
            "Keyword `OBS_HDU` is not present in the header, but `is_obs` given as True. Overriding `is_obs` to True. If this is not the desired behavior, please check the header `OBS_HDU`."
        )
        is_obs = True
    return is_obs, validation_findings


def check_instrument(header: fits.Header) -> List[str]:
    """
    Remind the user to register if the instrument is not a known SOLARNET instrument.

    Parameters
    ----------
    header : fits.Header
        The FITS header to check for the ``INSTRUME`` keyword.

    Returns
    -------
    findings : List[str]
        A list containing a message if the instrument is not known; empty if it is known.

    Notes
    -----
    If the ``INSTRUME`` keyword is missing or blank, no message is returned.
    If the instrument is not in the known instruments list, a message is printed and returned.
    """
    instrume = header.get("INSTRUME")
    # Check if INSTRUME is present and non-blank
    if not isinstance(instrume, str) or not instrume.strip():
        return []
    # Get the context keywords from the header
    header_context = _non_blank(header)

    # Check for Matches between Known Instruments and Header Context Keywords
    # This checks for case-insensitive but exact keyword set matches in the known instruments list
    # If one or the other has a different set of keywords, it will not match.
    if any(
        _non_blank(entry) == header_context
        for entry in _load_known_instruments().values()
    ):
        return []

    # Message to add CONTEXT_KEYWORDS to the known instruments list if not found
    instrument_key = "/".join(str(header[kw]).strip() for kw in header_context)
    message = (
        f"Instrument '{instrument_key}' is not in the list of instruments known to follow the "
        "SOLARNET recommendations. Please contact prits-group@astro.uio.no or create an "
        "issue at https://github.com/IHDE-Alliance/solarnet_metadata to have it added."
    )
    print(message)
    return [message]


def validate_fits_keyword_value_comment(
    keyword: str,
    value: Any,
    comment: Optional[str] = None,
    warn_empty_keyword: bool = False,
    warn_no_comment: bool = False,
    schema: Optional[SOLARNETSchema] = None,
    keyword_info: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """
    Validates a FITS keyword, value, and comment set according to FITS standard requirements.

    This function checks:
    - Keyword format (1-8 characters, A-Z, 0-9, -, _)
    - Value string representation
    - Comment format
    - Total FITS card length (must be ≤80 characters)
    - Valid values of the keyword if specified in the schema

    Special handling is applied for COMMENT and HISTORY keywords.

    Parameters
    ----------
    keyword : str
        The FITS keyword to validate.
    value : Any
        The value associated with the keyword.
    comment : Optional[str], default None
        The comment associated with the keyword.
    warn_empty_keyword : bool, default False
        Whether to add a warning if the keyword is empty.
    warn_no_comment : bool, default False
        Whether to add a warning if the comment is empty.
    schema : Optional[SOLARNETSchema], default None
        The schema to validate against. If None, the default SOLARNET schema is used.
    keyword_info : Optional[Dict[str, Any]], default None
        The schema information for the keyword, as returned by `get_keyword_info`.
        If None, it is looked up from the schema.

    Returns
    -------
    findings : List[str]
        A list of validation issues found; empty if the set is valid.
    """

    # Check if Custom Schema is provided
    if schema is None or not isinstance(schema, SOLARNETSchema):
        # Use the default schema
        schema = SOLARNETSchema()

    # Initialize Empty List for Findings
    findings = []

    # Check for Empty Keyword
    if not keyword or keyword.strip() == "":
        if warn_empty_keyword:
            findings.append(
                f"Invalid keyword '{keyword}': Must be 1-8 characters, containing only A-Z, 0-9, -, _."
            )
    # Check keyword format: 1-8 characters, A-Z, 0-9, -, _
    elif not isinstance(keyword, str) or not re.match(r"^[A-Z0-9_-]{1,8}$", keyword):
        findings.append(
            f"Invalid keyword '{keyword}': Must be 1-8 characters, containing only A-Z, 0-9, -, _."
        )

    # Optional: Warn if comment is empty
    if warn_no_comment and (not comment or str(comment).strip() == ""):
        findings.append(f"Keyword '{keyword}' has no comment.")

    # Handle special keywords: COMMENT, HISTORY, and BLANK
    if keyword in ["COMMENT", "HISTORY"]:
        # We'll handle this later.
        pass  # TODO Special handling for COMMENT and HISTORY
    else:
        # For regular keywords, validate value and comment
        # Validate Value can be of any type, but must be able to be cast to a string
        value_str = None
        try:
            value_str = str(value)
        except Exception as e:
            findings.append(f"Value for '{keyword}' cannot be cast to a string: {e}")

        # Comment must be a string or None
        if comment is not None and not isinstance(comment, str):
            findings.append(
                f"Comment for '{keyword}' must be a string (got {type(comment)})."
            )
        elif (
            value_str is not None
        ):  # Only check length if value_str conversion succeeded
            # Simulate the FITS card: "KEYWORD = value / comment"
            # - Columns 1-8: keyword (padded to 8 with spaces)
            # - Column 9: '='
            # - Column 10: space
            # - Columns 11-80: value + ' / ' + comment (up to 70 characters total)
            # String values are quoted in FITS cards. Embedded single quotes are doubled
            # per FITS rules (e.g., O'Brien -> 'O''Brien').
            if isinstance(value, str):
                escaped_value_str = value_str.replace("'", "''")
                value_str = f"'{escaped_value_str}'"

            # Build card with or without comment
            if comment is not None and str(comment).strip():
                card_str = f"{keyword.ljust(8)}= {value_str} / {comment}"
            else:
                card_str = f"{keyword.ljust(8)}= {value_str}"

            if len(card_str) > 80:
                findings.append(
                    f"FITS card for '{keyword}' exceeds 80 characters (length: {len(card_str)})."
                )

    # Check for Valid Values in the Schema
    if keyword_info is None:
        keyword_info = get_keyword_info(schema, keyword)
    if keyword_info:
        valid_values = keyword_info.get("valid_values", None)
        if valid_values and value not in valid_values:
            findings.append(
                f"Value '{value}' for keyword '{keyword}' is not in the list of valid values: {valid_values}."
            )

    return findings


def validate_fits_keyword_data_type(
    keyword: str,
    value: Any,
    schema: Optional[SOLARNETSchema] = None,
    keyword_info: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """
    Validates the data type of a FITS keyword value.

    Parameters
    ----------
    keyword : str
        The FITS keyword to validate.
    value : Any
        The value associated with the keyword.
    data_type : str
        The expected data type of the value.
    keyword_info : Optional[Dict[str, Any]], default None
        The schema information for the keyword, as returned by `get_keyword_info`.
        If None, it is looked up from the schema.

    Returns
    -------
    findings : List[str]
        A list of validation issues found; empty if the data type is valid.
    """
    # Check if Custom Schema is provided
    if schema is None or not isinstance(schema, SOLARNETSchema):
        # Use the default schema
        schema = SOLARNETSchema()

    findings = []

    # Check if the keyword is in the schema
    if keyword_info is None:
        keyword_info = get_keyword_info(schema, keyword)
    if not keyword_info:
        findings.append(
            f"Keyword '{keyword}' not found in the schema. Cannot Validate Data Type."
        )

    if keyword_info:
        # Make sure we have a data type for the keyword
        data_type = keyword_info.get("data_type", None)
        if not data_type:
            findings.append(
                f"Keyword '{keyword}' has no data type. Cannot Validate Data Type."
            )
        # Check if data type is known
        elif data_type not in DATA_TYPE_MAP:
            findings.append(f"Unknown data type '{data_type}' for keyword '{keyword}'.")
            return findings
        else:
            # Check if value can be cast to the expected data type
            try:
                # int() silently truncates non-integer numbers, so reject them
                if (
                    data_type == "int"
                    and isinstance(value, numbers.Number)
                    and not isinstance(value, numbers.Integral)
                ):
                    raise TypeError(
                        f"{type(value).__name__} value is not an integer and "
                        "cannot be cast to int without losing information"
                    )
                DATA_TYPE_MAP[data_type](value)
            except Exception as e:
                findings.append(
                    f"Value for '{keyword}' cannot be cast to data type '{data_type}': {e}"
                )

    return findings
