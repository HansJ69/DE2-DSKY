"""
programs/__init__.py — Centralni registr uzivatelskych programu DSKY.
Novy program staci naimportovat a zaregistrovat v PROGRAM_CLASSES.
"""

from programs.p00_idle import IdleProgram

PROGRAM_CLASSES = {
    IdleProgram.PROG_ID: IdleProgram,
}