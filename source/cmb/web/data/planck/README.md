# Planck 2018 (PR3) CMB power spectra

Released by the Planck Collaboration (Planck 2018 results. V. CMB power spectra and likelihoods, A&A 641, A5, 2020; VI. Cosmological parameters, A&A 641, A6, 2020), from the Planck Legacy Archive, fetched through IRSA's Planck archive on 13 December 2026 (archive planck_spectra.tgz, sha256 bde28332731eadf69625d2503bb3e650bab3f3aa1211813556a74fbce6a1823e).

- `COM_PowerSpect_CMB-{TT,TE,EE}-full_R3.0x.txt`: D_l = l(l+1)C_l/2π in µK² for each l, with lower and upper errors.
- `COM_PowerSpect_CMB-{TT,TE,EE}-binned_R3.0x.txt`: binned D_l with errors and the best fit per bin.
- `COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt`: the best-fit ΛCDM model's D_l (TT, TE, EE, BB, PP).

The page's physics panel draws these values as they are (test R9 in `science/checks/cmb_redo.py` checks it value by value against these files and their sha256 in `SHA256SUMS`, which FEAT-01 amendment 7 also lists). Based on observations obtained with Planck (www.esa.int/Planck), an ESA science mission with instruments and contributions directly funded by ESA Member States, NASA, and Canada.
