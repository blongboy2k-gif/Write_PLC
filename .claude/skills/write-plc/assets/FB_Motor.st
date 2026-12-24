(* FB_Motor - direct-on-line motor with run feedback.
   Owner : the only writer of the motor contactor output.
   Inputs: StopOk and OverloadOk are wired normally closed: TRUE = healthy, broken wire = stop.
   Codes : 0 none, 1 overload, 2 no run feedback, 3 feedback without command (welded contactor).
   Power : starts stopped. A start button held at power-up is ignored until released.
           FirstScan must be TRUE for exactly the first scan in RUN, and the block must be called
           in that scan. It is required where RunOut and InitDone can survive a power cycle
           (FX3U: wire M8002). InitDone alone only works if memory is cleared at start-up.
   Reset : clears the latch only. A new StartCmd edge is needed to run again. *)
FUNCTION_BLOCK FB_Motor
VAR_INPUT
    StartCmd   : BOOL;
    StopOk     : BOOL;
    Permissive : BOOL;
    OverloadOk : BOOL;
    RunFb      : BOOL;
    ResetCmd   : BOOL;
    FirstScan  : BOOL;
    FbTime     : TIME := T#2s;
END_VAR
VAR_OUTPUT
    RunOut    : BOOL;
    Running   : BOOL;
    Fault     : BOOL;
    FaultCode : INT;
END_VAR
VAR
    InitDone  : BOOL;
    StartEdge : R_TRIG;
    ResetEdge : R_TRIG;
    FbLost    : TON;
    FbStuck   : TON;
END_VAR

StartEdge(CLK := StartCmd);
ResetEdge(CLK := ResetCmd);

(* Timers look at the command issued in the previous scan.
   In the first scan that command may be a retained value, so both timers are held reset. *)
FbLost(IN := RunOut AND NOT RunFb AND NOT FirstScan, PT := FbTime);
FbStuck(IN := RunFb AND NOT RunOut AND NOT FirstScan, PT := FbTime);

(* A retained fault is dropped at start-up; a cause that is still present latches again below. *)
IF FirstScan OR (ResetEdge.Q AND InitDone) THEN
    Fault := FALSE;
    FaultCode := 0;
END_IF;

(* First fault wins. A cause that is still present latches again at once. *)
IF NOT Fault THEN
    IF NOT OverloadOk THEN
        FaultCode := 1;
    ELSIF FbLost.Q THEN
        FaultCode := 2;
    ELSIF FbStuck.Q THEN
        FaultCode := 3;
    END_IF;
    Fault := FaultCode <> 0;
END_IF;

(* Stop has priority over start. The first scan always stops, whatever was retained. *)
IF FirstScan OR NOT StopOk OR NOT Permissive OR Fault THEN
    RunOut := FALSE;
ELSIF StartEdge.Q AND InitDone THEN
    RunOut := TRUE;
END_IF;

Running := RunOut AND RunFb;
InitDone := TRUE;
END_FUNCTION_BLOCK
