(* FB_AnalogIn - raw count to engineering units with signal check.
   RawMin/RawMax   : counts at 0 % and 100 % of the signal (4 mA and 20 mA for a 4-20 mA loop).
   FaultLow/High   : counts below/above which the signal is bad (wire break, short circuit).
   On a bad signal Value holds the last good value and Valid = FALSE.
   The caller decides the safe reaction; do not control on Value while Valid = FALSE. *)
FUNCTION_BLOCK FB_AnalogIn
VAR_INPUT
    Raw       : INT;
    RawMin    : INT;
    RawMax    : INT;
    FaultLow  : INT;
    FaultHigh : INT;
    EuMin     : REAL;
    EuMax     : REAL;
END_VAR
VAR_OUTPUT
    Value     : REAL;
    Valid     : BOOL;
    ConfigErr : BOOL;
END_VAR

ConfigErr := RawMax <= RawMin;
Valid := NOT ConfigErr AND Raw >= FaultLow AND Raw <= FaultHigh;

IF Valid THEN
    (* Convert before subtracting: INT subtraction can overflow. *)
    Value := EuMin + (INT_TO_REAL(Raw) - INT_TO_REAL(RawMin)) * (EuMax - EuMin)
             / (INT_TO_REAL(RawMax) - INT_TO_REAL(RawMin));
END_IF;
END_FUNCTION_BLOCK
