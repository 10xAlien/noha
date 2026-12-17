"""Keychain boundary for the opt-in local public-recording experiment."""

import ctypes as c
import sys
from contextlib import ExitStack
from typing import Literal, Protocol

_SERVICE = b"org.noha.research.public-eeg.v1"
_UTF8 = 0x08000100
_NOT_FOUND = -25300
STATE_BYTES = 97


class KeyStoreError(Exception):
    """No usable protected storage. Never substitute a local file."""


class KeyStore(Protocol):
    """One opaque device secret and counter per directory. Caller serializes access."""

    def create(self, slot: bytes, state: bytes) -> None: ...
    def read(self, slot: bytes) -> bytes: ...
    def update(self, slot: bytes, state: bytes) -> None: ...
    def delete(self, slot: bytes) -> None: ...


def _validate(slot: bytes, state: bytes | None = None) -> None:
    if len(slot) != 32 or (state is not None and len(state) != STATE_BYTES):
        raise KeyStoreError


class MemoryKeyStore:
    """Explicit test double. Share one instance to simulate vault restarts."""

    def __init__(self) -> None:
        self._items: dict[bytes, bytes] = {}

    def create(self, slot: bytes, state: bytes) -> None:
        _validate(slot, state)
        if slot in self._items:
            raise KeyStoreError
        self._items[slot] = state

    def read(self, slot: bytes) -> bytes:
        _validate(slot)
        if slot not in self._items:
            raise KeyStoreError
        return self._items[slot]

    def update(self, slot: bytes, state: bytes) -> None:
        _validate(slot, state)
        if slot not in self._items:
            raise KeyStoreError
        self._items[slot] = state

    def delete(self, slot: bytes) -> None:
        _validate(slot)
        self._items.pop(slot, None)


def _framework(name: str) -> c.CDLL:
    return c.CDLL(f"/System/Library/Frameworks/{name}.framework/{name}")


def _symbol(library: c.CDLL, name: str) -> int:
    pointer = c.c_void_p.in_dll(library, name).value
    if not pointer:
        raise KeyStoreError
    return pointer


def _native() -> tuple[c.CDLL, c.CDLL]:
    """Declare every ABI signature before passing a pointer across the boundary."""
    cf = _framework("CoreFoundation")
    sec = _framework("Security")
    ptr, index = c.c_void_p, c.c_ssize_t
    refs = c.POINTER(ptr)
    for function, args, result in (
        (cf.CFStringCreateWithCString, [ptr, c.c_char_p, c.c_uint32], ptr),
        (cf.CFDataCreate, [ptr, c.c_char_p, index], ptr),
        (cf.CFDataGetTypeID, [], c.c_ulong),
        (cf.CFGetTypeID, [ptr], c.c_ulong),
        (cf.CFDataGetLength, [ptr], index),
        (cf.CFDataGetBytePtr, [ptr], ptr),
        (cf.CFArrayCreate, [ptr, refs, index, ptr], ptr),
        (cf.CFDictionaryCreate, [ptr, refs, refs, index, ptr, ptr], ptr),
        (cf.CFRelease, [ptr], None),
        (sec.SecKeychainCopyDefault, [refs], c.c_int32),
        (sec.SecItemAdd, [ptr, refs], c.c_int32),
        (sec.SecItemCopyMatching, [ptr, refs], c.c_int32),
        (sec.SecItemUpdate, [ptr, ptr], c.c_int32),
        (sec.SecItemDelete, [ptr], c.c_int32),
    ):
        function.argtypes = args
        function.restype = result
    return cf, sec


type Operation = Literal["create", "read", "update", "delete"]


def _item(operation: Operation, slot: bytes, state: bytes | None) -> bytes:
    """Use only this user's default file-based Keychain, including for updates."""
    cf, sec = _native()
    with ExitStack() as stack:

        def retain(pointer: int | None) -> int:
            if not pointer:
                raise KeyStoreError
            stack.callback(cf.CFRelease, pointer)
            return pointer

        def dictionary(entries: dict[str, int]) -> int:
            n = len(entries)
            keys = (c.c_void_p * n)(*(_symbol(sec, key) for key in entries))
            values = (c.c_void_p * n)(*entries.values())
            # Core Foundation type callbacks retain values and compare string keys by value.
            return retain(
                cf.CFDictionaryCreate(
                    None,
                    keys,
                    values,
                    n,
                    c.addressof(c.c_byte.in_dll(cf, "kCFTypeDictionaryKeyCallBacks")),
                    c.addressof(c.c_byte.in_dll(cf, "kCFTypeDictionaryValueCallBacks")),
                )
            )

        chain = c.c_void_p()
        if sec.SecKeychainCopyDefault(c.byref(chain)) != 0:
            raise KeyStoreError
        default = retain(chain.value)
        attrs = {
            "kSecClass": _symbol(sec, "kSecClassGenericPassword"),
            "kSecAttrService": retain(cf.CFStringCreateWithCString(None, _SERVICE, _UTF8)),
            "kSecAttrAccount": retain(
                cf.CFStringCreateWithCString(None, slot.hex().encode("ascii"), _UTF8)
            ),
        }
        if operation == "create":
            attrs["kSecUseKeychain"] = default
        else:
            # The stack keeps the sole array element alive until the array is released.
            attrs["kSecMatchSearchList"] = retain(
                cf.CFArrayCreate(None, c.byref(chain), 1, None)
            )
        if operation == "read":
            attrs["kSecReturnData"] = _symbol(cf, "kCFBooleanTrue")
            attrs["kSecMatchLimit"] = _symbol(sec, "kSecMatchLimitOne")
            result = c.c_void_p()
            if sec.SecItemCopyMatching(dictionary(attrs), c.byref(result)) != 0:
                raise KeyStoreError
            data = retain(result.value)
            if (
                cf.CFGetTypeID(data) != cf.CFDataGetTypeID()
                or cf.CFDataGetLength(data) != STATE_BYTES
            ):
                raise KeyStoreError
            raw = cf.CFDataGetBytePtr(data)
            if not raw:
                raise KeyStoreError
            return c.string_at(raw, STATE_BYTES)
        if operation == "delete":
            if sec.SecItemDelete(dictionary(attrs)) not in (0, _NOT_FOUND):
                raise KeyStoreError
            return b""
        if state is None:
            raise KeyStoreError
        value = {"kSecValueData": retain(cf.CFDataCreate(None, state, len(state)))}
        if operation == "create":
            status = sec.SecItemAdd(dictionary(attrs | value), None)
        else:
            status = sec.SecItemUpdate(dictionary(attrs), dictionary(value))
        if status != 0:
            raise KeyStoreError
        return b""


class MacKeychain:
    """Lazy adapter. No framework operations until explicitly enrolling, proving or deleting."""

    def _call(self, operation: Operation, slot: bytes, state: bytes | None = None) -> bytes:
        _validate(slot, state)
        if sys.platform != "darwin":
            raise KeyStoreError
        try:
            return _item(operation, slot, state)
        except (AttributeError, OSError, ValueError, c.ArgumentError) as exc:
            raise KeyStoreError from exc

    def create(self, slot: bytes, state: bytes) -> None:
        self._call("create", slot, state)

    def read(self, slot: bytes) -> bytes:
        return self._call("read", slot)

    def update(self, slot: bytes, state: bytes) -> None:
        self._call("update", slot, state)

    def delete(self, slot: bytes) -> None:
        self._call("delete", slot)
