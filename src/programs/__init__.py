"""
programs/__init__.py — Centralni registr uzivatelskych programu DSKY.
Novy program staci naimportovat a zaregistrovat v PROGRAM_CLASSES.
"""

from programs.p00_idle import IdleProgram
from programs.p02_calc import CalcProgram
from programs.p99_fun import FunProgram


PROGRAM_CLASSES = {
    IdleProgram.PROG_ID: IdleProgram,
    CalcProgram.PROG_ID: CalcProgram,
    FunProgram.PROG_ID: FunProgram,

}