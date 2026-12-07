"""LB: stage IJ tm-text-03 (the localized TM names and descriptions for IJ_tms3's tm-03).

IJ_tms3 rebinds IJ_tms' output labels (tm-03, price-05, tm-text-03) when it is imported, so importing it first makes
IN_tm_text.stage() read tm-03 and write tm-text-03. Deterministic: it rewrites the same files. Private D: only.
"""
import IJ_tms3  # noqa: F401  (side effect: ij.OUT / ij.PRICE / ij.TEXT)
import IN_tm_text

if __name__ == '__main__':
    IN_tm_text.stage()
