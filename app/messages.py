"""All user-facing messages required by the SRS, written in ONE place.

The texts marked "SRS" are copied word-for-word from the SRS
(Sections 3.2 and 4.1) and must not be changed.
"""

# SRS messages (verbatim)
DUPLICATE_ACCOUNT = "Username or email already exists"                         # FR-03
LOGIN_FAILED = "The username or password is incorrect. Please try again"      # FR-05
SELECT_IMAGE = "Please select an image"                                        # UC-3
UNSUPPORTED_FILE = "Unsupported file type or size"                             # FR-10
ANALYSIS_FAILED = "Analysis failed. Please try again"                          # FR-16
NO_SCANS = "No previous scans found"                                           # UC-5
ACCESS_DENIED = "Access denied"                                                # FR-19, FR-21
NO_DATA = "No data yet"                                                        # UC-6
ESTIMATE_NOTICE = ("This result is an estimate produced by an AI model, "
                   "not forensic proof.")                                      # FR-14, NFR-R4

# Supporting messages (not specified word-for-word in the SRS)
REGISTER_SUCCESS = "Account created successfully. Please log in."
LOGGED_OUT = "You have been logged out."
LOGIN_REQUIRED = "Please log in to continue."
SESSION_EXPIRED = "Your session has expired. Please log in again."
SERVICE_UNAVAILABLE = "The service is temporarily unavailable. Please try again later."
FORM_EXPIRED = "Your form has expired. Please refresh the page and try again."
PAGE_NOT_FOUND = "Page not found"
UNEXPECTED_ERROR = "Something went wrong. Please try again."
