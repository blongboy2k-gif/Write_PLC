(* FB_ClampSeq - step sequence template: extend, dwell, retract, with a timeout per move.
   StepNo: 0 idle, 10 extend, 20 dwell, 30 retract, 900 fault.
   Outputs are decoded from StepNo in one place, so the two solenoids can never be on together.
   Loss of StopOk or a fault removes both outputs. What the cylinder then does depends on the
   valve type: check it in the risk assessment.
   Reset : 900 to 0. A new StartCmd edge is needed; the cylinder must be home. *)
FUNCTION_BLOCK FB_ClampSeq
VAR_INPUT
    StartCmd  : BOOL;
    StopOk    : BOOL;
    AtExt     : BOOL;
    AtRet     : BOOL;
    ResetCmd  : BOOL;
    DwellTime : TIME := T#1s;
    MoveTime  : TIME := T#5s;
END_VAR
VAR_OUTPUT
    ExtendOut  : BOOL;
    RetractOut : BOOL;
    Busy       : BOOL;
    Done       : BOOL;
    Fault      : BOOL;
    FaultStep  : INT;
    StepNo       : INT;
END_VAR
VAR
    InitDone  : BOOL;
    StartEdge : R_TRIG;
    ResetEdge : R_TRIG;
    MoveTmr   : TON;
    DwellTmr  : TON;
END_VAR

StartEdge(CLK := StartCmd);
ResetEdge(CLK := ResetCmd);
MoveTmr(IN := (StepNo = 10 AND NOT AtExt) OR (StepNo = 30 AND NOT AtRet), PT := MoveTime);
DwellTmr(IN := StepNo = 20, PT := DwellTime);
Done := FALSE;                      (* one-scan pulse *)

IF StepNo <> 0 AND StepNo <> 900 AND (NOT StopOk OR MoveTmr.Q OR (AtExt AND AtRet)) THEN
    FaultStep := StepNo;
    StepNo := 900;
ELSE
    CASE StepNo OF
        0:
            IF StartEdge.Q AND InitDone AND StopOk AND AtRet AND NOT AtExt THEN
                StepNo := 10;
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
        900:
            IF ResetEdge.Q AND StopOk THEN
                StepNo := 0;
                FaultStep := 0;
            END_IF;
    ELSE
        FaultStep := StepNo;
        StepNo := 900;
    END_CASE;
END_IF;

ExtendOut  := StepNo = 10 OR StepNo = 20;
RetractOut := StepNo = 30;
Busy       := StepNo = 10 OR StepNo = 20 OR StepNo = 30;
Fault      := StepNo = 900;
InitDone   := TRUE;
END_FUNCTION_BLOCK
