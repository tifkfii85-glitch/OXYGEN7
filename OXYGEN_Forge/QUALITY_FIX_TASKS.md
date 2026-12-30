# OXYGEN Forge - Quality Fix Tasks

Engine commit: `5439af7`. 'Visual' means sampled still frames, not watched in motion.

## Q01 [P0] MC clothing palette
- Status: done
- Problem: Blue hoodie
- Fix: Near-black, magenta trim, cyan strings (MC_OUTFIT). From the written spec; the reference image never arrived
- Files: engine/cast.py, chars.py, inserts.py, characters/base_character/
- Test shots: 8,48,65,184
- Validation: visual sheet
- Commit: 5439af7

## Q02 [P0] Seating / furniture contact
- Status: done, visual approval pending
- Problem: Seats sliced through bodies, hips too low
- Fix: Seat registry; pelvis on seat; billboard on seat front edge; chair spawned if none; lap drawn
- Files: engine/contact.py, sets.py, chars.py, render.py, gl.py
- Test shots: 12,103,117
- Validation: test_quality.py: every seated actor has a seat; visual
- Commit: 5439af7

## Q03 [P0] Character collision
- Status: partial: 13 -> 7 overlaps
- Problem: Heads overlapping
- Fix: One constant offset per shot for non-subject, standing actors
- Files: engine/staging.py
- Test shots: 215,216,225,229,241,242,243 still overlap
- Validation: test_quality.py
- Commit: 5439af7

## Q04 [P0] 2.5D depth ordering
- Status: done, limited
- Problem: Sorted by distance, not view depth
- Fix: Sorted along view axis; seated actors in front of their seat
- Files: engine/gl.py
- Test shots: 103,205
- Validation: visual
- Commit: 5439af7

## Q05 [P0] Close-up safe framing
- Status: done, limited
- Problem: Cut heads, half faces
- Fix: Focus head lift; push secondary half faces in or out (seated and moving actors excluded)
- Files: engine/staging.py
- Test shots: -
- Validation: visual on samples only
- Commit: 5439af7

## Q06 [P0] Prop / hand attachment
- Status: partial
- Problem: Offered cup missing
- Fix: Props follow the wrist: phone, cup, paper, money. Cup added to shots 1,2,6,7,8,65
- Files: engine/chars.py, corrections.py
- Test shots: 2,65
- Validation: visual; paper/money not yet assigned to shots
- Commit: 5439af7

## Q07 [P0] Ground contact
- Status: seated only
- Problem: Feet of seated actors
- Fix: Ankles reach floor or dangle from high seats
- Files: engine/chars.py
- Test shots: 12
- Validation: visual; standing contact unchanged
- Commit: 5439af7

## Q08 [P1] Natural body acting
- Status: basic
- Problem: Static cutouts
- Fix: Weight shift, breathing, head motion, gesture ease-in (config full.acting)
- Files: engine/chars.py, render.py
- Test shots: full render
- Validation: not reviewed in motion
- Commit: 5439af7

## Q09 [P1] Facial acting
- Status: basic
- Problem: Expression without body reaction
- Fix: Head/shoulder reaction for surprised, angry, sad
- Files: engine/chars.py
- Test shots: -
- Validation: not reviewed in motion
- Commit: 5439af7

## Q10 [P1] Mouth timing
- Status: preserved
- Problem: Narration mouth movement
- Fix: Previous corrections kept; no new lip sync
- Files: -
- Test shots: 46,49,99
- Validation: unchanged code path
- Commit: n/a

## Q11 [P1] Background micro-motion
- Status: basic
- Problem: Frozen extras
- Fix: Slow gaze turn and posture at reduced strength
- Files: engine/render.py
- Test shots: -
- Validation: not reviewed in motion
- Commit: 5439af7

## Q12 [P1] Group-shot staging
- Status: partial
- Problem: Even lines, same pose
- Fix: Collision spacing only; no pose/depth variation added
- Files: engine/staging.py
- Test shots: -
- Validation: -
- Commit: 5439af7

## Q13 [P1] Lighting consistency
- Status: not changed
- Problem: -
- Fix: Magenta trim keeps the dark outfit readable
- Files: -
- Test shots: 184
- Validation: visual
- Commit: n/a

## Q14 [P1] Financial tag safety
- Status: preserved
- Problem: -
- Fix: Previous tag corrections kept; tags follow moved actors
- Files: -
- Test shots: 12
- Validation: no full audit
- Commit: n/a

---
# Reference-inspired pass (2026-12-28)

| ID | Pri | Task | Status | Change | Files | Test |
|---|---|---|---|---|---|---|
| R01 | P0 | Soundscape per location | done, not listened to | Stereo layered synthesized beds with random events | engine/soundscape.py, audio.py | mix measured |
| R02 | P0 | Applause / crowd | done, not listened to | Per-person tempo, tone, position, swell and decay | engine/soundscape.py | - |
| R03 | P0 | Mix | done | Ducking, limiter, about -16 LUFS, stereo | engine/audio.py | ebur128 |
| R04 | P0 | Environment life | partial | Coffee steam, passing car and clouds outside the cafe | engine/sets.py | all shots draw |
| R05 | P0 | Vehicles | done | Sloped cabin, glass, round wheels with hubs, lamps, bumpers | engine/sets.py | stills |
| R06 | P0 | Colour and light | done | Set colours more saturated and warmer; characters untouched | engine/gl.py | stills |
| R07 | P0 | Smooth gestures | partial | Gesture ease-out with small overshoot | engine/chars.py | not reviewed in motion |
| R08 | P0 | Hair | not changed | No defect found in sampled stills | - | - |
| R09 | P1 | Editing pace / camera | not changed | References cut about every 1.6 s, ours 2.1 s | - | - |


## v2 pass carried into episode_002 (2026-12-31)
| Task | Status | Fix | Files | Test |
|---|---|---|---|---|
| P0-01..05 background life | done | micro-actions, passers, animated crowd | engine/life.py, render.py, sets.py | frame review |
| P0-07 head overlaps | done | threshold .88, free-seat moves | staging.py, direction | test_quality: 0 |
| P0-12/13 stereo, loudness | done | two-pass loudnorm, delivered-file checks | produce.py, validation/full.py | -16.0 LUFS, -1.7 dBTP |
| P0-17 listening QA | not done | no audio playback in this environment | - | - |
| P1-06 graphics QA | done | smaller flying sheet, mask label, garage disc, arena wall | inserts.py, sets.py | frame review |
