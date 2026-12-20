# EU EMC and exposure regulation notes for the MRI field study

These notes flag where the study setup or its results touch European regulation. None of
them blocks the simulation work. Limit values must be taken from the current harmonised
standard texts before results are compared with them; numbers below that are not quoted
from a standard are marked as such.

## 1. Which act applies to the scanner

The MR scanner is a medical device under Regulation (EU) 2017/745 (MDR). Its EMC is shown
through the harmonised standards EN 60601-1-2 (EMC of medical electrical equipment) and
EN 60601-2-33 (particular requirements for MR equipment), not through the EMC Directive
2014/30/EU. The building, room and shielding are site installation matters.

## 2. Emission class and the urban setting (flag)

Under EN 55011 / CISPR 11 an MR scanner is Group 2 equipment (RF energy generated
intentionally). It is normally Class A (not for domestic environments). An installation in a
mixed urban area next to residential buildings is the situation Class A warns about.
**Flag:** if the study's receivers stand for dwellings, the relevant comparison is the
Class B (residential) limits, which are much stricter.

## 3. Frequency ranges and the quantity to compare (flag)

- 23.6 MHz (0.55 T) lies below 30 MHz. CISPR 11 specifies radiated disturbance there as a
  **magnetic field** (dB(uA/m)), measured with a loop antenna. Compare |H| from this model.
- 63.6 MHz (1.5 T) and 123.2 MHz (3 T) lie above 30 MHz, where limits are an **electric field**
  (dB(uV/m)). Compare |E|.
- Conversion: dB(uA/m) = 20 log10(|H| / 1e-6), dB(uV/m) = 20 log10(|E| / 1e-6).
- CISPR 11 in-situ measurement of Group 2 equipment is done at a distance from the exterior
  wall of the building (30 m in the editions we know; check the edition in force). The 40 m
  FEM domain covers that point directly; it does not rely on extrapolation.

## 4. Spectrum and safety services (flag)

123.2 MHz lies inside the aeronautical VHF band (117.975 to 137 MHz), a safety-of-life service
protected under the ITU Radio Regulations and national frequency plans. Leakage from a 3 T
installation at that frequency deserves an explicit statement in any paper. 23.6 and 63.6 MHz
are in fixed/mobile allocations; no special flag.

## 5. Human exposure

- General public: Council Recommendation 1999/519/EC reference levels for 10 to 400 MHz are
  28 V/m and 0.073 A/m (rms, 6-minute average). National rules may be stricter.
- Workers: Directive 2013/35/EU; MRI work has a conditional derogation (Article 10).
- The model uses 1 A. Real body-coil currents are pulsed and larger; results must be scaled
  with the actual coil current and duty cycle before comparing with any limit. Emission
  limits use quasi-peak/average detectors, so pulse shape matters.

## 5a. Public access above a level -1 room (MRI-2, flag)

In MRI-2 cases 2 and 3 the ceiling slab is flush with the ground and nothing stands on it, so
a member of the public can stand about 1.65 m above the loop centre (receivers at 1 and 2 m
height directly above the room). That point is closer to the coil than any receiver in case
1 and should be checked against the 1999/519/EC reference levels, after scaling to the real
coil current. Access to the area above the room may need to be controlled.

## 6. RF shielding of the room (flag)

Real MR rooms sit inside an RF shield (Faraday cage), typically specified for about 80 to
100 dB attenuation across the scanner frequency, and tested per EN 50147-1 (shielding
effectiveness of enclosures). Cases 1 to 3 model concrete only, with no RF shield. In MRI-2
case 3 the rebar cage (0.2 m mesh, 15 mm bars) is not an RF shield in the EN 50147-1 sense:
case 3 will show how much it attenuates, but it is neither specified nor tested to the 80 to
100 dB of an MR shield. That is a
worst case, or a shield-failure scenario, and is not a compliant installation. The paper
should say so, and a shielded case should be added as a reference.

## References

- Regulation (EU) 2017/745 on medical devices (MDR).
- Directive 2014/30/EU (EMC Directive).
- EN 60601-1-2:2015 + A1:2021; EN 60601-2-33.
- EN 55011 / CISPR 11 (ISM equipment, radio disturbance limits).
- Council Recommendation 1999/519/EC; Directive 2013/35/EU.
- EN 50147-1 (shielded anechoic chambers, shielding effectiveness).
- ITU Radio Regulations, Article 5 (frequency allocations).
