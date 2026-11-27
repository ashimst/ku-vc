# Recording the KU-VC Demo Video

A short guide to recording a clean 5-7 minute video of the system, for the proposal or as a backup in case a live demo
fails. The narration and click path follow [DEMO.md](DEMO.md).

## 1. Prepare (10 min)

```bash
cd ~/ku-vc/infra && ./start.sh
cd ~/ku-vc && .venv/bin/python scripts/prepare_demo.py
```

- Browser: a fresh profile (no extensions or bookmarks bar), zoom **125 %**, window 1600×900.
- Open the tabs listed in DEMO.md "Before you present". Close everything else, including Slack and email.
- Turn off Windows notifications (Focus assist → Alarms only).
- Have `demo-kit/` open in Explorer for drag-and-drop of QR images.

## 2. Record

**Tool:** OBS Studio (free) or the Windows Snipping Tool screen recorder (Win + Shift + R).

| Setting | Value |
|---|---|
| Resolution / FPS | 1920×1080, 30 fps |
| Format | MP4 (H.264) |
| Audio | Headset mic, noise suppression on; record narration live or add it afterwards |
| Cursor | Highlight clicks (OBS: "cursor highlight" filter, or Windows mouse "show location") |

## 3. Shot list (≈ 6 min)

| # | Scene | Length | Must show |
|---|---|---|---|
| 1 | Title slide + problem | 0:30 | "Laminated card → signed credential" |
| 2 | `did.json` on GitHub Pages | 0:20 | KU public key on the open web |
| 3 | Student wallet → Add Student ID → KU sign-in | 0:45 | The 8 issuance steps lighting up; card + QR; `credentialSubject.id` = device key |
| 4 | Present to Library | 0:30 | Green ✓, only photo / name / school |
| 5 | Health card → Clinic; Fitness → Employer | 0:50 | Different claims per desk; Nepali labels |
| 6 | Tampered JSON | 0:25 | Red ✕ "tampered" |
| 7 | Revoke → wait → Library | 0:45 | Purple ⊘ "Revoked by the university" (cut the waiting time) |
| 8 | Add `hospital_internship.py` → new desk | 0:50 | One file + restart = new verifier with a custom rule |
| 9 | Dashboard | 0:30 | Real counts; "anonymous by design" |
| 10 | Closing slide | 0:20 | 52 tests · ~2 GB RAM · NPR 0 · next phase |

## 4. Edit and publish

- Cut the dead time while waiting for revocation (≈ 60 s) and container restarts.
- Add captions in English; optionally Nepali subtitles for scenes 4-5.
- Export 1080p MP4 under 200 MB. Name it `KU-VC_demo_<yyyy-mm-dd>.mp4`.
- Store it next to the proposal. Upload only to KU-controlled storage, and mark it **"synthetic data"** in the description.

## 5. After recording

```bash
rm -f ~/ku-vc/verifier-pages/policies/hospital_internship.py && docker restart ku-verifier-pages
.venv/bin/python scripts/prepare_demo.py     # reset the dashboard for the next run
```
