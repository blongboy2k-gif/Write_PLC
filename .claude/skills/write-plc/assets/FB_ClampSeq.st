(* FB_ClampSeq - step sequence template: extend, dwell, retract, with a timeout per move
   and an operator-commanded return to home.
   StepNo: 0 idle, 10 extend, 20 dwell, 30 retract, 40 homing, 900 fault.
   Codes : 0 none, 1 StopOk lost, 2 move timeout, 3 both end sensors on,
           4 HomeOk lost while homing, 5 invalid step, 6 AtExt lost during dwell.
           FaultStep holds the step that failed.
   Outputs are decoded from StepNo in one place, so the two solenoids can never be on together.
   Loss of StopOk or a fault removes both outputs. What the cylinder then does depends on the
   valve type: see references/clampseq.md and check it in the risk assessment.
   Power : starts at step 0 with both outputs off. Buttons held at power-up are ignored.
           FirstScan must be TRUE for exactly the first scan in RUN, and the block must be called
           in that scan. It is required where StepNo and InitDone can survive a power cycle
           (FX3U: wire M8002). InitDone alone only works if memory is cleared at start-up.
   Reset : 900 to 0, no motion. Refused while StopOk is off or both end sensors are on.
   Home  : from 0 only, on a new HomeCmd edge with StopOk and HomeOk. It opens the clamp.
           HomeOk is the machine's permission to retract (area clear, part supported). It defaults
           to FALSE, so homing stays disabled until it is wired.
   Start : a new StartCmd edge; the cylinder must be home. *)
FUNCTION_BLOCK FB_ClampSeq
VAR_INPUT
    StartCmd  : BOOL;
    StopOk    : BOOL;
    AtExt     : BOOL;
    AtRet     : BOOL;
    ResetCmd  : BOOL;
    DwellTime : TIME := T#1s;
    MoveTime  : TIME := T#5s;
    HomeCmd   : BOOL;
    HomeOk    : BOOL := FALSE;
    FirstScan : BOOL;
END_VAR
VAR_OUTPUT
    ExtendOut  : BOOL;
    RetractOut : BOOL;
    Busy       : BOOL;
    Done       : BOOL;
    Fault      : BOOL;
    FaultStep  : INT;
    StepNo     : INT;
    FaultCode  : INT;
END_VAR
VAR
    InitDone  : BOOL;
    StartEdge : R_TRIG;
    ResetEdge : R_TRIG;
    HomeEdge  : R_TRIG;
    MoveTmr   : TON;
    DwellTmr  : TON;
END_VAR

(* Drop retained state before anything reads it. Step 0 also resets both timers below, and
   InitDone = FALSE blocks an edge seen in this scan. *)
IF FirstScan THEN
    StepNo := 0;
    FaultStep := 0;
    FaultCode := 0;
    InitDone := FALSE;
END_IF;

StartEdge(CLK := StartCmd);
ResetEdge(CLK := ResetCmd);
HomeEdge(CLK := HomeCmd);
MoveTmr(IN := (StepNo = 10 AND NOT AtExt) OR ((StepNo = 30 OR StepNo = 40) AND NOT AtRet),
        PT := MoveTime);
DwellTmr(IN := StepNo = 20, PT := DwellTime);
Done := FALSE;                      (* one-scan pulse *)

(* First cause wins: the code is written only on the way into step 900. *)
IF StepNo <> 0 AND StepNo <> 900 THEN
    IF NOT StopOk THEN
        FaultCode := 1;
    ELSIF AtExt AND AtRet THEN
        FaultCode := 3;
    ELSIF StepNo = 40 AND NOT HomeOk THEN
        FaultCode := 4;
    ELSIF StepNo = 20 AND NOT AtExt THEN
        FaultCode := 6;
    ELSIF MoveTmr.Q THEN
        FaultCode := 2;
    END_IF;
END_IF;

IF StepNo <> 900 AND FaultCode <> 0 THEN
    FaultStep := StepNo;
    StepNo := 900;
ELSE
    CASE StepNo OF
        0:
            IF StartEdge.Q AND InitDone AND StopOk AND AtRet AND NOT AtExt THEN
                StepNo := 10;
            ELSIF HomeEdge.Q AND InitDone AND StopOk AND HomeOk AND NOT AtRet THEN
                StepNo := 40;
            END_IF;
        10:
            IF AtExt THEN StepNo := 20; END_IF;
        20:
            IF DwellTmr.Q THEN StepNo := 30; END_IF;
        30:
            IF AtRet THEN
                StepNo := 0;
                Done := TRUE;
            END_IF;
        40:                         (* no Done pulse: homing is not a finished cycle *)
            IF AtRet THEN StepNo := 0; END_IF;
        900:
            IF ResetEdge.Q AND StopOk AND NOT (AtExt AND AtRet) THEN
                StepNo := 0;
                FaultStep := 0;
                FaultCode := 0;
            END_IF;
    ELSE
        FaultCode := 5;
        FaultStep := StepNo;
        StepNo := 900;
    END_CASE;
END_IF;

ExtendOut  := StepNo = 10 OR StepNo = 20;
RetractOut := StepNo = 30 OR StepNo = 40;
Busy       := StepNo = 10 OR StepNo = 20 OR StepNo = 30 OR StepNo = 40;
Fault      := StepNo = 900;
InitDone   := TRUE;
END_FUNCTION_BLOCK
