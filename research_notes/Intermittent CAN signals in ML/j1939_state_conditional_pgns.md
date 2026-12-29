# SAE J1939: state-conditional / intermittent transmission for SPN 3030 and SPN 5052 (PGN 61452, ETC8)

> Research note. Scope: what the SAE standard **specifies** vs what vendors/OEMs **implement**, for the
> question "is it expected behaviour for SPN 3030 and SPN 5052 to be absent much of the time?"
> The primary standard (J1939-71 / J1939DA) is paywalled; everything below is flagged as
> **verified against a quotable source**, **search-snippet level**, or **could not verify**.

---

## Q1. What PGN carries SPN 3030 and SPN 5052?

### Takeaway
Both parameters live in the **same parameter group: PGN 61452, "Electronic Transmission Controller #8"
(acronym ETC8)**. This is verified from two independent public sources plus a live diagnostic capture,
so the PGN assignment can be treated as established.

### Cited Findings
- SPN 3030 "Transmission Torque Converter Ratio" — containing PGN listed as **61452, Electronic Transmission Controller #8**; source document given as J1939DA — [isobus.net SPN record (id 2397)](https://www.isobus.net/isobus/pGNAndSPN/2397?type=SPN)
- SPN 5052 "Transmission Clutch/Converter Input Speed" — containing PGN listed as **61452, Electronic Transmission Controller #8**; source document given as J1939DA — [isobus.net SPN record (id 2398)](https://www.isobus.net/isobus/pGNAndSPN/2398?type=SPN)
- PGN 61452 record: PG Label "Electronic Transmission Controller #8", **PG Acronym "ETC8"**, and exactly six linked SPNs: **3030** (Transmission Torque Converter Ratio), **5052** (Transmission Clutch/Converter Input Speed), **10150** (Transmission Torque Converter Lockup Inhibit Indicator), **10151** (Transmission Torque Converter Lockup Inhibit Reason), **10152** (Transmission Shift Inhibit Reason), **23297** (Transmission Explicit Manual Mode Indicator) — [isobus.net PGN record (id 2397, type=PGN)](https://www.isobus.net/isobus/pGNAndSPN/2397?type=PGN)
- Independent academic corroboration: a peer-reviewed J1939 data-fusion paper's Appendix A table lists "PGN 61452 | ETC8 | Electronic Transmission Controller #8 | 3030 (Transmission Torque Converter Ratio)" among the messages it logged from a heavy-duty vehicle — [Girbés et al., *Sensors* 19(16):3515, 2019, Appendix A](https://pmc.ncbi.nlm.nih.gov/articles/PMC6719239/)
- Independent field corroboration: a publicly reachable fleet diagnostics report shows a live value for SPN 5052 "Transmission Clutch/Converter Input Speed" (599.125) decoded **under PGN 61452** — [SOARR diagnostics report](https://app.soarr.com/diagnostics/report/?id=25bb1566-4ce1-4c6b-81d8-56b2e58f6c83&o=239&u=3138) (search-snippet level; page is a customer report, not documentation)
- isobus.net is a public mirror of J1939 definitions; its PGN/SPN records cite their source document as **J1939DA** and its PG Notes field reads verbatim: *"See https://www.sae.org/standards/content/j1939da_202412/ for details"* — [isobus.net PGN 61452](https://www.isobus.net/isobus/pGNAndSPN/2397?type=PGN)

### Inferences
- Because 3030 and 5052 are in the **same PGN**, they cannot be independently absent for protocol
  reasons: if ETC8 is not on the wire, *both* are missing, and in the same frames. Any measurement
  showing materially different absence patterns for the two (see Q6) is therefore evidence about the
  logger/decoder or about sentinel-vs-silence handling, not about two different transmission policies.
- ETC8's membership list is revealing: four of its six SPNs are **inhibit/indicator/reason status
  parameters** (10150/10151/10152/23297), i.e. ETC8 is a "transmission state and inhibit reporting"
  group, the kind of PG whose content is only meaningful in particular converter/shift states. That
  makes state-conditional *content* plausible on its face — but see Q2/Q3: plausibility is not a citation.

### Gaps
- isobus.net exposes name + containing PGN only. **Data length, resolution, offset, data range, SP type
  and "SP Position In PG" are all literally "Not set"** on both SPN records and on the PGN record, so
  field widths and scaling for 3030/5052 **could not be verified** from any public source. Do not assume them.

---

## Q2. Is ETC8 (PGN 61452) documented as transmitted only in certain transmission / torque-converter states, or at a conditional/variable rate? What is its specified rate?

### Takeaway
**No. I found no document — standard mirror, vendor doc, OEM doc or paper — stating that ETC8 is
transmitted only in particular transmission or converter states.** I also could not obtain ETC8's
specified transmission rate from any public source: the only field that would carry it reads
"Not set" on the public mirror and points back to the paywalled Digital Annex. So the claim
"state-conditional transmission is expected for 3030/5052" is **unsupported by any source I could
reach** — it is neither confirmed nor refuted.

### Cited Findings
- isobus.net's PGN 61452 record shows **"Transmission Rate: Not set"**, along with "PG Data Length: Not set" and "Default Priority: Not set"; the notes field only redirects to the paid J1939DA — [isobus.net PGN 61452](https://www.isobus.net/isobus/pGNAndSPN/2397?type=PGN). The same "Transmission Rate: Not set" emptiness is visible on other isobus.net PGN pages (e.g. [PGN 61451 ESC1](https://www.isobus.net/isobus/pGNAndSPN/2396?type=PGN)), i.e. the mirror systematically omits rates rather than ETC8 being a special case.
- The academic paper that logged ETC8 gives **no rate for it**; its only general statement is that J1939 "transmission rates vary from 10 ms, for high-priority nodes, to 1 s, for low-priority nodes" — [Girbés et al., *Sensors* 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6719239/)
- What J1939-71 itself provides per parameter group, per Kvaser's published overview, is a single field: **"Transmission repetition rate (a time interval or on request)"** — [Kvaser, *J1939 Overview* (PDF)](https://openimu.readthedocs.io/en/stable/_downloads/70f3cd2fc752d397712469227547970d/Kvaser-J1939-Overview.pdf)
- Conditional/non-periodic rates **do exist** in J1939 but are explicitly spelled out in the rate field where they apply: DM3/DM11-type groups are listed with rate **"On Request"**, and DM8 (PGN 65232) is listed with rate **"In response to DM7"** — [scanned J1939 parameter tables](https://www.scribd.com/document/334638181/J1939-pdf) (search-snippet level; a Scribd-hosted scan I could not open directly)
- Vendor-level framing of the same point: "Most J1939 messages are transmitted on the CAN bus at a fixed periodic rate, but some are only transmitted 'on-request'" — [CSS Electronics, J1939 Explained](https://www.csselectronics.com/pages/j1939-explained-simple-intro-tutorial)
- ETC8 **is** a message Allison TCMs are documented as handling: an Allison 4th-Generation controls training deck's acronym list defines ETC8 as the "J1939 Electronic Transmission Controller #8 message" and contains a "TCM Parameters Broadcast" chart — [Allison J1939 Datalink Communication training deck](https://www.scribd.com/document/504895545/J1939-Datalink-Communication) (search-snippet level; 2005 GM-era deck hosted on Scribd, could not be opened to read the broadcast-rate table)
- Searching specifically for torque-converter-lockup-conditional broadcasting returned nothing: the lockup *state* is a 2-bit field inside **ETC1 (PGN 61442)** and no source describes ETC1 or any PG being sent only while lockup is active — [Enovation Controls J1939 mapping (PGN 61442, torque converter lockup status)](https://www.enovationcontrols.com/uploaded/documents/pdfs/0710174.pdf)

### Inferences
- The structure of J1939-71 argues **against** undocumented state-conditional silence being the norm:
  the standard gives each PG exactly one rate field, and where transmission is conditional it says so
  in that field ("On Request", "In response to DM7"). A PG that silently stops in some vehicle states,
  with no such annotation, would be an implementation choice rather than specified behaviour.
- Conversely, since ETC8's rate field is exactly what is paywalled, **it is entirely possible that
  J1939DA lists ETC8 with a non-periodic or conditional rate string** (e.g. "As required" / event-based).
  Resolving Q1-the-decision therefore needs one look at the J1939DA row for PGN 61452 — that single
  cell is the crux and no free mirror reproduces it.
- Vehicle-specific note: the dataset truck is a 2014 Kenworth T270, Class 6, which would carry an
  **Allison 5- or 6-speed automatic** (the 1000/2000-family; 2500-series units are documented on the
  Class 7 K370, not Class 6) — [Kenworth K270/K370 2014 brochure](https://fr.kenworth.com/media/z1adxjnb/k270-k370-june-2014.pdf), [T270 drivetrain listing](https://www.cittrucks.com/product/kenworth-t270/). The authoritative statement of what that TCM broadcasts and when is Allison's per-calibration "Datalink Communications" document, which is dealer/extranet-gated.

### Gaps
- **ETC8's specified transmission rate: could not verify.** Not in isobus.net, not in any vendor doc,
  not in the paper that logged it. One Chinese-language blog labels PGN 61452 as "Fuel Consumption Data,
  200-500 ms", which contradicts every other source and should be treated as wrong.
- **No wording found, quotable or otherwise, that ties ETC8 transmission to converter lockup state,
  shift activity, or any other transmission state.** I searched the standard mirrors, Allison/Eaton
  service documentation, Vector/Kvaser/CSS tooling docs and the J1939 logging literature.
- Allison's and Eaton's own J1939 integration guides (the documents that would settle OEM behaviour)
  are behind dealer portals; the only public Allison material found was a 2005 training deck visible
  in snippet form only.

---

## Q3. Documented "not available" / "not supported" encodings — would a non-reporting ECU send a sentinel instead of going silent?

### Takeaway
**Yes — the documented J1939 behaviour for "I don't have this value" is to transmit a sentinel, not to
stop transmitting.** That is stated explicitly in vendor documentation of J1939-71 and is a hard
requirement in the FMS profile. This makes **silence the unusual case**, exactly as the coordinator
suspected. The specific encodings for 3030 and 5052, however, depend on their field widths, which I
could not verify.

### Cited Findings
- Kvaser, describing J1939-71 transmission: *"when a device does not have data available for a given parameter, the byte that should have contained this parameter is set to 'not available' (0xFF) so that a receiver knows that the data is missing"* — [Kvaser, *J1939 Overview*](https://openimu.readthedocs.io/en/stable/_downloads/70f3cd2fc752d397712469227547970d/Kvaser-J1939-Overview.pdf)
- Same source, on J1939-71's encoding convention: *"If the most significant byte of a parameter has the value 0xFE this indicates an error and if the value is 0xFF this indicates that the parameter is not available."* — [Kvaser, *J1939 Overview*](https://openimu.readthedocs.io/en/stable/_downloads/70f3cd2fc752d397712469227547970d/Kvaser-J1939-Overview.pdf)
- Same source, worked example of a real EEC1 frame `0xFF FF 82 DF 1A FF FF FF`: *"Data bytes 1, 2, 6, 7 and 8 in this example are not available and are therefore set to 0xFF. No raw parameter value (single byte) could have the value 0xFF."* — i.e. a PG is **still broadcast at full rate with unsupported slots filled with sentinels** — [Kvaser, *J1939 Overview*](https://openimu.readthedocs.io/en/stable/_downloads/70f3cd2fc752d397712469227547970d/Kvaser-J1939-Overview.pdf)
- Tooling-vendor restatement: *"A data byte of 0xFF (255) reflects N/A data, while 0xFE (254) reflects an error."* — [CSS Electronics, J1939 Explained](https://www.csselectronics.com/pages/j1939-explained-simple-intro-tutorial)
- Two-byte widths: not-available is 0xFFFF and the SAE error range is 0xFE00-0xFEFF — [IQAN developer forum, J1939 error/NA handling](https://forum.iqan.se/communities/1/topics/83-j1939-error-caterpillar-ecm) (vendor forum, not the standard)
- The FMS profile makes the sentinel rule mandatory: *"If the information is not available the function/data has to be sent as not available according to SAE"* and *"If no information is sent, then it has to be sent as 'not available'"*; reserved fields are sent as "FF (not available)"; it also notes *"Data might be not available during ignition off"* — [FMS-Standard interface description v02.00 (2010) (PDF)](https://www.thierry-lequeu.fr/data/fms_document_ver02.00vers_11_11_2010.pdf) (search-snippet level: I located the document and these quoted lines via search; I did not render the PDF myself)
- 2-bit status parameters follow the matching convention 00/01 = states, **10 = error, 11 = not available** — shown in vendor CAN specs using the same J1939 field pattern — [Scania-lineage CAN/FMS specification](https://www.scribd.com/document/337757854/zdr-ksmstep05-fms-gb-pdf), [EDC7 CAN specification](https://www.scribd.com/document/563160830/EDC7C1-CAN-Specification) (both search-snippet level)

### Inferences
- If an Allison TCM on this truck did not have a converter ratio or clutch-input speed to report, the
  **documented** behaviour is to keep broadcasting ETC8 and fill those SPN slots with all-ones. Observed
  *silence* of the whole PG is therefore not the standard's prescribed way of saying "not available".
- That leaves three candidate explanations for observed absence, which the standards material does not
  let me choose between: (a) ETC8 genuinely has a non-periodic rate in J1939DA (unverifiable here),
  (b) the Allison TCM implements conditional broadcasting of ETC8 (OEM choice, undocumented publicly),
  or (c) the absence is a logging/decoding artefact — a logger that records on-change, a filtered or
  rate-limited gateway, or a second CAN bus. (c) deserves explicit elimination before (a) or (b) is
  asserted in a write-up.

### Gaps
- **The actual sentinel values for SPN 3030 and SPN 5052 could not be verified**, because their data
  lengths are "Not set" on the only public mirror. Do not state a width or sentinel for them without
  the Digital Annex. (A speed parameter is conventionally 2 bytes at 0.125 rpm/bit and a ratio
  conventionally 2 bytes, but I have **no** source for these two specifically, and the brief explicitly
  forbids guessing field widths.)
- Whether J1939DA marks either SPN as "not supported by this ECU" in any machine-readable way: no source found.

---

## Q4. Is there a documented J1939 receiver rule for a parameter that stops arriving — timeout, hold-last-value, or invalidate?

### Takeaway
**I found no J1939 application-layer rule for this, and I believe that is a real absence rather than a
search failure.** The timeouts that *are* standardised (T1-T4) belong to J1939-21's multi-packet
transport protocol and have nothing to do with a periodic PG going quiet. In practice the staleness
timeout is left to the integrator, and vendor tooling exposes it as a configurable per-PGN watchdog.

### Cited Findings
- The standardised J1939 timers are transport-protocol session timers: a hold timeout of ~1050 ms
  "corresponding to T4 in the specification", used for "session invalidation upon reception of a hold
  message" — [Linux kernel J1939 patch discussion](https://patchew.org/linux/20260504221833.53629-1-alexander.hoelzl@gmx.net/); the T1-T4 set is also summarised in [vendor J1939 troubleshooting notes](https://industrialmonitordirect.com/blogs/knowledgebase/troubleshooting-j1939-communication-with-ifm-plcs-and-diesel-ecus)
- Staleness handling is presented as **application logic the integrator must write**: a CODESYS/J1939 watchdog example flags a PGN's status false once its timeout expires, with the rationale that *"RPM can have a valid value of 0 however if the CAN message is not being received it is unknown if the data value of 0 reflects the actual engine RPM"* — [Enovation Controls, CAN message watchdog example](https://support.enovationcontrols.com/hc/en-us/articles/51078456692243-Codesys-Example-CAN-Message-Watchdog-Using-J1939-Librrary)
- Gateways implement it as a configurable reception cycle: *"A PGN timeout occurs when the configured reception cycle (100ms in your case) expires without receiving the expected message"*, and all-0xFF input data indicates the buffer is in its uninitialised state because no valid J1939 data is arriving — [Siemens PN/J1939 link troubleshooting](https://industrialmonitordirect.com/blogs/knowledgebase/pn-j1939-s7-1200-can-bus-connection-timeout-troubleshooting)
- Evidence that no canonical multiple-of-rate rule exists: a product with a **fixed 5 s timeout on all J1939 parameters** broke for PGNs sent at 10 s intervals, and a user had to *propose* making the default a multiple of the message frequency — [Enovation Controls forum](https://enovationcontrols.com/pvforumarchive/viewtopic4742.html?t=99)
- One gateway documents the inverse behaviour on the transmit side — *"some messages are not transmitted if data has not been changed"* — i.e. change-of-state suppression is a known vendor behaviour, not a J1939 rule — [vendor J1939 interface manual](https://manualslib.com/manual/2317992/Mitsubishi-Electric-Melsec-F-Fx3u-J1939.html?page=63) (search-snippet level)

### Inferences
- There is **no "hold last value" or "invalidate after N cycles" rule to cite** at the J1939
  application layer. Consequently, how to treat a gap in logged data is a modelling decision the
  standard does not constrain — which also means a reviewer cannot demand a standards-based
  justification for forward-fill vs mask, only a defensible empirical one.
- The widely repeated "timeout = 3x repetition rate" heuristic is folklore: I could not find it in any
  source, standard or vendor, and one vendor case shows products shipping with arbitrary fixed timeouts.

### Gaps
- **Could not verify** whether J1939-71 or J1939-21 contains any sentence about receiver behaviour on a
  missing periodic PG. Both are paywalled and no secondary source quotes such a sentence.

---

## Q5. Is "state-conditional silence" a named phenomenon in J1939 practice?

### Takeaway
**No. There is no established term for it, and no literature or vendor page that names it as a
phenomenon.** The vocabulary that exists describes *specified* non-periodic transmission
("on-request", "in response to DM7") or *observed* irregularity ("gaps", "asynchronous", "jitter",
"dropout"). Using the phrase "state-conditional silence" in a write-up means coining it, which is
fine if labelled as such but should not be presented as J1939 terminology.

### Cited Findings
- Specified-conditional vocabulary: PG rate values of **"On Request"** and **"In response to DM7"** (DM8, PGN 65232) — [scanned J1939 parameter tables](https://www.scribd.com/document/334638181/J1939-pdf) (search-snippet level); plus the Request PGN (RQST, 00EA00) mechanism for pulling a PG — [Vector, *Introduction to J1939* (PDF)](https://openimu.readthedocs.io/en/stable/_downloads/485b90241ac5f9eb2605af674fd36cdc/Vector%20AN-ION-1-3100_Introduction_to_J1939.pdf)
- Observed-irregularity vocabulary from the only peer-reviewed J1939 logging paper I found that discusses it: *"we found that, for some variables, there were gaps without any data"*; *"some low-priority messages might come unevenly due to bus overload"*; *"some low-priority CAN messages come asynchronously"*; *"These two lower priority variables often come asynchronously due to large jitter"*; and notably *"has a variable transmission rate dependent on the engine speed"* — [Girbés et al., *Sensors* 19(16):3515, 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6719239/)
- Practitioner framing of why a logged bus lacks parameters: *"you will not necessarily have gained access to all the available J1939 data"* and *"some data is only available by requesting the data via the CAN bus"*; in one truck only "85 of 142 CAN IDs" decoded, the rest being proprietary — [CSS Electronics, J1939 Explained](https://www.csselectronics.com/pages/j1939-explained-simple-intro-tutorial)
- Multi-bus framing: "many of today's heavy duty vehicles have 2 or more parallel CAN bus networks", so a single-bus log can be systematically incomplete — [practitioner post](https://groups.google.com/g/petijobsmi/c/MbG0fDXLjnY) (low-quality source; use only as context)

### Inferences
- The closest *citable* precedent for the project's situation is the *Sensors* 2019 paper: a
  peer-reviewed J1939 logging study that (i) logged **PGN 61452/ETC8 specifically**, (ii) reported
  "gaps without any data" for some variables, (iii) reported a variable transmission rate for at least
  one parameter, and (iv) **excluded data segments by vehicle state** ("the data segments where the
  clutch was active and no effective gear was engaged are not considered"). That is the paper to cite
  for "irregular availability of transmission-related J1939 channels is a known, published condition
  that practitioners handle by exclusion", which is a defensible claim — unlike "the standard says
  ETC8 is state-conditional", which is not.

### Gaps
- No academic or vendor source names or systematically studies conditional PGN presence; I found no
  paper quantifying per-PGN availability across vehicles.

---

## Q6. Context check: SPN 2979 shows "11b = Not available" rather than silence. Is the sentinel the usual pattern, making silence the unusual one?

### Takeaway
**Yes.** SPN 2979 sits in a different, continuously broadcast engine PG (EEC2, PGN 61443), and its
recurring "11b = not available" is textbook J1939: the PG keeps arriving, the field says "no value".
That is the documented pattern (Q3). ETC8's behaviour in this dataset is the deviation from it — but
the project's own measurements suggest 3030 and 5052 are **not** deviating in the same way, which
matters for how the finding is framed.

### Cited Findings
- SPN 2979 "Vehicle Acceleration Rate Limit Status" is listed among the SPNs of **PGN 61443**, which is the **Electronic Engine Controller 2 (EEC2)** message — [isobus.net PGN 61443 record](https://www.isobus.net/isobus/pGNAndSPN/1842?type=PGN) (search-snippet level: the SPN-to-PGN link came from the search result for that page, which I did not render directly)
- EEC2 is one of the standard high-rate engine PGs used in logging studies (SPNs 91 and 92 taken from PGN 61443) — [Girbés et al., *Sensors* 2019, Appendix A](https://pmc.ncbi.nlm.nih.gov/articles/PMC6719239/)
- 2-bit status fields encode 10 = error and **11 = not available** — [Scania-lineage CAN/FMS spec](https://www.scribd.com/document/337757854/zdr-ksmstep05-fms-gb-pdf) (search-snippet level)
- The sentinel-rather-than-silence rule is explicit in the FMS profile: *"If no information is sent, then it has to be sent as 'not available'"* — [FMS-Standard interface description v02.00](https://www.thierry-lequeu.fr/data/fms_document_ver02.00vers_11_11_2010.pdf) (search-snippet level)

### Inferences
- **Flag for the coordinator — the project's own numbers do not support treating 3030 and 5052 as the
  same phenomenon, and 5052 does not look like silence at all.** From
  `/home/ap9107/TruckIDMe/outputs/reports/sampling_rate_delta_t.md`: 3030 has mode 50 Hz, mean 23.10 Hz,
  dropout 53.8%, **max gap 10.16 s**, mean dt 0.0433 s, median dt 0.0200 s; 5052 has mode 50 Hz, mean
  25.08 Hz, dropout 49.8%, **max gap 0.21 s**, mean dt 0.0399 s, median dt 0.0200 s. A ~50% deficit with
  a 0.21 s worst-case gap and a mean dt of exactly ~2x the median is the signature of **a channel whose
  true cadence is ~25 Hz (≈40 ms) being scored against an assumed 50 Hz nominal**, not of a channel
  that goes quiet in certain states. 3030 shares that bimodality but additionally has a genuine
  multi-second blackout (10.16 s ≈ 500 missed 20 ms slots), which *is* a real stop of transmission.
  So: 5052 ≈ wrong assumed native rate; 3030 ≈ wrong assumed native rate **plus** at least one true
  blackout. Since both ride in the same PGN (Q1), the 10 s ETC8 blackout should also appear in 5052 —
  it does not, which points at the decode/resample path rather than the bus. Worth one direct check of
  the raw `Time3030` / `Time5052` columns before any conditional-transmission claim is published.
  (This inference is from the repo's own tables, not from any standard.)
- For comparison, 2979 in the same report shows mean 67.08 Hz against mode 50 Hz with 0.0% dropout —
  i.e. an over-sampled, never-absent channel carrying a sentinel, consistent with the documented pattern.

### Gaps
- Whether the ORNL logger recorded ETC8 on-change or on-arrival, and whether it was rate-limited, is
  not addressed by any standards source; it is a dataset question.
