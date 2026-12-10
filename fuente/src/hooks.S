// S107 - naked varargs forwarders for Engine.dll error exports.
// Layout on entry (cdecl varargs): [esp] ret, [esp+4] fmt, [esp+8..] varargs.
// We call a C helper with (fmt, va_list) then tail-jump into the trampoline
// which re-executes the stolen 5-byte prologue and resumes the original.
.intel_syntax noprefix

.globl _RxFatal_hook
_RxFatal_hook:
    push ebp
    mov  ebp, esp
    push eax                    // preserve volatile regs for paranoia
    push ecx
    push edx
    lea  eax, [ebp+12]          // va_list == &first vararg
    push eax
    push dword ptr [ebp+8]      // fmt
    call _RixOnFatal
    add  esp, 8
    pop  edx
    pop  ecx
    pop  eax
    mov  esp, ebp
    pop  ebp                    // stack back to caller frame
    jmp  dword ptr [_g_tramp_fatal]

.globl _RixWarning_hook
_RixWarning_hook:
    push ebp
    mov  ebp, esp
    push eax
    push ecx
    push edx
    lea  eax, [ebp+12]
    push eax
    push dword ptr [ebp+8]
    call _RixOnWarning
    add  esp, 8
    pop  edx
    pop  ecx
    pop  eax
    mov  esp, ebp
    pop  ebp
    jmp  dword ptr [_g_tramp_warn]

.globl _RixInfo_hook
_RixInfo_hook:
    push ebp
    mov  ebp, esp
    push eax
    push ecx
    push edx
    lea  eax, [ebp+12]
    push eax
    push dword ptr [ebp+8]
    call _RixOnInfo
    add  esp, 8
    pop  edx
    pop  ecx
    pop  eax
    mov  esp, ebp
    pop  ebp
    jmp  dword ptr [_g_tramp_info]
