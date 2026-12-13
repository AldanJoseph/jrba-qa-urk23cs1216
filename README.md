# 

# \# SeatBook 1.0 – Aavaram Travels QA Assessment

# 

# Register Number: URK23CS1216

# 

# \## Project Overview

# 

# JRBA Software Tester / QA Analyst assessment covering unit, API and UI testing of SeatBook 1.0.

# 

# \## Required Commands

# 

# | Command | Purpose |

# |---|---|

# | `python -m sut` | Start the SeatBook application |

# | `python -m pytest -m "not ui"` | Run non-UI tests |

# | `python -m pytest -m ui --headed` | Run browser tests visibly |

# | `python -m pytest --junitxml=out/results.xml` | Run all tests and generate XML results |

# | `python qa\_metrics.py out/results.xml bugs.csv traceability.csv` | Generate QA metrics and release decision |

## Final QA Results

| Metric | Result |
|---|---|
| Total automated tests | 135 |
| Passed | 121 |
| Expected failures | 14 |
| Unexpected failures | 0 |
| Pass rate | 100% |
| Requirement coverage | 100% |
| Open Critical defects | 1 |
| Open Major defects | 7 |
| Open Minor defects | 2 |
| Release decision | NO-GO |

The release does not meet the SRS exit criteria because one Critical and seven Major defects remain open. Expected failures are excluded from the pass rate.




