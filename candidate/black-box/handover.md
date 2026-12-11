# ATLAS-6R — Level 2 Engineering Handover

## 1. Verified facts

- Robot: ATLAS-6R, six degrees of freedom.
- Tool offset: dTool = 0.14 m. Source: packages/robot-model/index.js
- Gripper grasp radius: 0.032 m. Source: packages/robot-model/index.js
- Allowed speedScale: 0.05 to 1.0. Source: packages/robot-model/index.js
- Each move command adds 0.15 seconds overhead. Source: packages/robot-model/index.js
- IK defaults to ROBOT_MODEL.homeJoints when seedJoints is omitted. Source: packages/kinematics/index.js, lines 377-395.
- IK ranks branches by joint-space distance from the seed. Source: packages/kinematics/index.js, line 514.
- inspectGripper() reports holdingObjectId and grasp quality. Source: packages/simulation-engine/index.js, lines 449-460.
- Releasing above 45 mm can cause UNSAFE_DROP_HEIGHT. Source: shift record 01 and packages/simulation-engine/index.js, lines 975-1026.

## 2. Updated workcell facts

- MC-412 (2026-12-09): baffle_main height changed from 0.28 m to 0.42 m.
- Old TCP height advice of 0.36 m is outdated.
- Processing Station B shifted +40 mm along +Y.
- Sensor noise enabled; maximum unheld-object position error is 0.012 m.
- Gripper slip may occur on the first attempt at Station A.

## 3. Contradictions and outdated claims

- The old 0.28 m baffle height is obsolete after MC-412.
- The claim that maximum speedScale is 0.80 is false; source limit is 1.0.
- Shift Beta's suggestion to rewrite kinematics for the slip fault is unsupported.
- REC-06 confirms a transient GRIPPER_SLIP_FAULT; opening and retrying succeeded.

## 4. Evidence records

- 01_shift_alpha_log.md: tool offset, obstacle clearance, unsafe drop guidance.
- 02_experiment_speed_cap.json: REC-02, speed limit experiment.
- 03_experiment_ik_flip.md: REC-03, IK branch flips and seedJoints.
- 04_maintenance_change_order.txt: MC-412 workcell changes.
- 05_shift_beta_contradiction.md: incorrect diagnosis and speed claim.
- 06_raw_fault_trace.json: REC-06, transient gripper slip and successful retry.
- 07_open_questions.md: REC-07, remaining verification questions.

## 5. Next engineer actions

1. Pass previous joint positions as seedJoints to intermediate IK calls.
2. After closeGripper(), inspect the result and inspectGripper().
3. On confirmed GRIPPER_SLIP_FAULT, open and retry safely.
4. Descend to destination resting height before opening the gripper.
5. Test noisy scans and shifted Station B across multiple seeds.
6. Benchmark all six required scenarios before and after optimization.
7. Never weaken collision checks, skip pick/place, exceed speedScale 1.0, or modify packages/ and scenarios/public/.
