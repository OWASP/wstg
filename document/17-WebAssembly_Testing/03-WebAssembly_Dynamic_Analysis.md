# WebAssembly Dynamic Analysis

|ID          |
|------------|
|WSTG-WASM-03|

## Summary

Dynamic analysis evaluates a WebAssembly (Wasm) module by executing it within its host runtime (primarily modern web browsers) and observing its behavior in real time. While static analysis maps declared interfaces and embedded data at rest, dynamic analysis examines runtime execution state, live linear memory mutations, cross-boundary data flows between JavaScript (JS) and Wasm, and client-side decision logic.

Because browser-based WebAssembly runs inside an isolated sandbox without direct access to the Document Object Model (DOM), network, or platform Application Programming Interfaces (APIs), it interacts with the application exclusively through imported host functions and exported module entry points. Modules compiled from C, C++, Rust, or Go usually exchange only numeric values (`i32`, `i64`, `f32`, `f64`) with the host. Higher-level data types, such as strings, arrays, JavaScript Object Notation (JSON) payloads, and cryptographic tokens, are passed across the boundary as numeric memory pointers (offsets) into the module's linear memory. Modules that use reference types (`externref`) or WebAssembly garbage collection (Wasm GC), such as Kotlin/Wasm or Dart builds, can also receive JavaScript values directly and keep objects outside linear memory.

This test case provides an operational methodology for:

- Intercepting the module lifecycle using pre-load script injection, fetch breakpoints, and automated ECMAScript 6 (ES6) boundary proxies.
- Resolving memory pointers passed to exported functions and extracting plaintext data directly from linear memory.
- Inspecting and altering live linear memory via native browser developer tools.
- Setting runtime instruction breakpoints on disassembled WebAssembly Text Format (WAT) representations.
- Interacting directly with exported functions from the browser console.

## Test Objectives

- Intercept the module loading pipeline (`WebAssembly.instantiate`, `WebAssembly.instantiateStreaming`, and `new WebAssembly.Instance`) to capture references to active instances and memory segments.
- Capture and log bidirectional function calls, arguments, memory pointers, and return values crossing the JS/Wasm boundary without violating runtime proxy invariants.
- Dereference numeric memory pointers to reconstruct strings, structures, and sensitive parameters exchanged between JavaScript and WebAssembly.
- Search, inspect, and monitor live linear memory (`WebAssembly.Memory`) for transient secrets, unencrypted credentials, and authorization states using native browser tooling.
- Debug executing modules at runtime using instruction-level breakpoints within disassembled WAT views.
- Test client-side business logic and validation routines by invoking exported functions with crafted inputs via the browser console.

## How to Test

### Manual Interception via DevTools Fetch Breakpoints

When an application fetches a `.wasm` binary and only looks up `WebAssembly.instantiate` or `WebAssembly.instantiateStreaming` after the fetch has started (for example, inside a `.then()` callback or after an `await`), you can freeze execution prior to module instantiation using native browser breakpoints:

1. Open DevTools (`F12`) and select the **Sources** tab.
2. In the right-hand panel, expand **XHR/fetch Breakpoints** (**XHR Breakpoints** in Firefox) and click **+**.
3. Enter `.wasm` (so the breakpoint triggers when the request URL contains `.wasm`).
4. Refresh the page.
5. Execution pauses as soon as the network request for the `.wasm` binary is initiated. At this stage, you have two options:
   - Manual scope inspection: DevTools shows async call stacks by default. Set a breakpoint on the `WebAssembly.instantiate` (or `instantiateStreaming`) call that runs after the fetch, and resume execution (`F8`) to inspect the `importObject` in the **Scope** pane.
   - Console hook injection: For loaders that look up the Wasm instantiation functions after the fetch starts, paste the boundary proxy script (detailed in the next section) into the **Console** and press **Resume script execution** (`F8`).

Note on direct streaming calls: In loaders that pass `fetch()` directly as an argument, such as `WebAssembly.instantiateStreaming(fetch("app.wasm"), importObject)` (the canonical Go `wasm_exec.js` pattern), the JavaScript engine resolves the `WebAssembly.instantiateStreaming` function reference before evaluating `fetch()`. Replacing `WebAssembly.instantiateStreaming` in the console while paused at the fetch breakpoint will not intercept that in-flight call. To reliably hook all loading patterns, inject the proxy script before page load using DevTools Local Overrides (see [WebAssembly Reconnaissance (WSTG-WASM-01)](01-WebAssembly_Reconnaissance.md)) or an intercepting proxy's response modification rule (such as a ZAP Replacer rule that inserts the script into the page or loader JavaScript).

### Automated Boundary Interception via ES6 Proxies

WebAssembly exports are non-configurable and non-writable data properties on the module instance. Directly wrapping `instance.exports` in a standard proxy target causes modern JavaScript engines (such as V8) to throw a `TypeError` regarding proxy invariants.

To capture both imports and exports transparently without breaking host runtime initialization or function identity checks, clone export descriptors into a mutable object proxy and cache the wrapper functions. Use `globalThis` rather than `window` so the hook works inside both main browser threads and Web Workers.

Inject the following script prior to module instantiation (via DevTools Local Overrides, a browser userscript, an intercepting proxy, or during an eligible breakpoint):

```javascript
/**
 * WebAssembly Boundary Hook (ES6 Proxy)
 * Intercepts asynchronous and synchronous WebAssembly instantiation to capture
 * references to the active module instance and linear memory on globalThis.
 * Clones non-configurable export descriptors into a mutable target with cached
 * wrappers to satisfy JS proxy invariants and preserve function identity.
 */
(() => {
  const createSafeProxy = (realObj, boundaryName) => {
    const mutableTarget = Object.assign({}, realObj);
    const wrapperCache = new Map();
    return new Proxy(mutableTarget, {
      get(target, prop) {
        const val = realObj[prop];
        if (typeof val !== "function") return val;
        if (!wrapperCache.has(prop)) {
          wrapperCache.set(prop, function (...args) {
            console.group(`[Wasm Boundary] ${boundaryName} -> ${String(prop)}()`);
            console.log("Arguments:", args);
            try {
              const res = val.apply(this, args);
              console.log("Returned:", res);
              return res;
            } catch (err) {
              console.error("Execution Error:", err);
              throw err;
            } finally {
              console.groupEnd();
            }
          });
        }
        return wrapperCache.get(prop);
      }
    });
  };

  const hookImports = (importObject = {}) =>
    Object.fromEntries(
      Object.entries(importObject).map(([k, v]) => [
        k,
        typeof v === "object" && v !== null ? createSafeProxy(v, `Import [${k}]`) : v
      ])
    );

  const hookInstance = (instance, importObject) => {
    globalThis._wasmInstance = instance;
    globalThis._wasmMemory =
      instance.exports.memory ||
      instance.exports.mem ||
      importObject?.env?.memory;
    const safeExports = createSafeProxy(instance.exports, "Export");
    console.log("[+] Live Wasm module hooked (Imports & Exports captured).");
    return new Proxy(instance, {
      get: (t, p) => (p === "exports" ? safeExports : Reflect.get(t, p, t))
    });
  };

  const origStreaming = WebAssembly.instantiateStreaming;
  if (typeof origStreaming === "function") {
    WebAssembly.instantiateStreaming = async (source, imports = {}) => {
      const res = await origStreaming(source, hookImports(imports));
      return { module: res.module, instance: hookInstance(res.instance, imports) };
    };
  }

  const origInstantiate = WebAssembly.instantiate;
  WebAssembly.instantiate = async (bytesOrModule, imports = {}) => {
    const res = await origInstantiate(bytesOrModule, hookImports(imports));
    return res.instance
      ? { module: res.module, instance: hookInstance(res.instance, imports) }
      : hookInstance(res, imports);
  };

  const OrigInstance = WebAssembly.Instance;
  WebAssembly.Instance = function (module, imports = {}) {
    const instance = new OrigInstance(module, hookImports(imports));
    return hookInstance(instance, imports);
  };
  WebAssembly.Instance.prototype = OrigInstance.prototype;
})();
```

### Resolving Pointers and Reading Memory

When interacting with web forms or APIs, WebAssembly functions accept pointers rather than raw strings. For example, passing the string `"hello"` to an Emscripten-compiled export produces console output similar to:

```text
[Wasm Boundary] Export -> _emscripten_stack_alloc()
Arguments: [6]
Returned: 65520

[Wasm Boundary] Export -> greetings()
Arguments: [65520]
Returned: undefined
```

In this trace:

1. `_emscripten_stack_alloc(6)` allocates 6 bytes (5 ASCII characters + null terminator `\0`) and returns memory pointer `65520`.
2. `greetings(65520)` takes the pointer as its argument.

The pointer value itself isn't meaningful. It depends on the compiler version, the configured stack size and what the module has already allocated, so expect a different number on each target. What matters is matching the value an allocator returns with the argument a later export receives.

Dereference this pointer and read the underlying value directly from linear memory via the browser console:

```javascript
// Read null-terminated UTF-8 string at a specific byte offset
function readWasmString(offset, maxLength = 256) {
  if (!globalThis._wasmMemory) return null;
  const memoryView = new Uint8Array(globalThis._wasmMemory.buffer);
  let end = offset;
  while (end < offset + maxLength && end < memoryView.length && memoryView[end] !== 0) {
    end++;
  }
  return new TextDecoder("utf-8").decode(memoryView.slice(offset, end));
}

// Example: Dereference the captured pointer 65520
console.log("Extracted String:", readWasmString(65520));
// Output: "hello"
```

### Live Memory Inspection via DevTools Memory Inspector

Linear memory is exposed as an `ArrayBuffer` (or `SharedArrayBuffer` when threads are enabled). When cryptographic routines, session tokens, or API credentials are decrypted or constructed during runtime, they reside in this buffer.

Modern Chromium-based browsers feature a built-in Memory Inspector:

1. Open DevTools and select the **Console** tab.
2. Type `globalThis._wasmMemory.buffer` and press Enter.
3. Click the small memory icon next to the returned `ArrayBuffer` (or right-click and select **Inspect in Memory Inspector**).
4. The Memory Inspector panel provides an interactive hex/ASCII viewer:
   - Enter a byte offset (such as `65520` or hex `0xfff0`) in the navigation bar to jump directly to target data.
   - Inspect data representations as unsigned/signed 8/16/32-bit integers, floating-point numbers, or ASCII characters.

#### Searching Live Memory for Transient Indicators

Scan active linear memory for secrets that were not visible during static analysis. Decode the buffer using the `latin1` label (which engines map to `windows-1252`) rather than `utf-8`. This preserves a strict 1:1 mapping between string character indices and raw byte offsets, keeping the reported index accurate (note that bytes `0x80` to `0x9F` decode to `windows-1252` punctuation, so avoid byte-range patterns like `[^\x00-\x7F]`):

```javascript
function searchLiveMemory(pattern, flags = "g") {
  if (!globalThis._wasmMemory) {
    console.error("No active Wasm memory reference captured.");
    return [];
  }
  const buffer = new Uint8Array(globalThis._wasmMemory.buffer);
  // Use latin1 (windows-1252) to map each byte to exactly one character, keeping match.index accurate
  // Decode a copy, since TextDecoder rejects views over a SharedArrayBuffer (threaded builds)
  const text = new TextDecoder("latin1").decode(buffer.slice());
  const regex = new RegExp(pattern, flags);
  const matches = [];
  let match;
  while ((match = regex.exec(text)) !== null) {
    matches.push({ match: match[0], byteOffset: match.index });
  }
  return matches;
}

// Example: Search live memory for JSON Web Tokens (JWTs), bearer tokens, or AWS keys
console.table(
  searchLiveMemory("(Bearer\\s[A-Za-z0-9\\-_\\.]+|AKIA[0-9A-Z]{16}|eyJ[A-Za-z0-9\\-_\\.]+)")
);
```

### Interactive Invocation and Argument Crafting

Evaluate client-side validation and business logic by invoking exported functions directly from the browser console, bypassing user interface (UI) restrictions. If a sensitive action succeeds after forcing a client-side check, verify whether the server independently enforces authorization and input validation.

When invoking an export that requires a string or byte array, allocate memory using the module's heap allocator (`malloc`, `_malloc`, or `__wbindgen_malloc` for Rust/wasm-bindgen builds). Memory from `_emscripten_stack_alloc` can be overwritten by the next call into the module, so if it is the only allocator exported, wrap the allocation, the write, and the call in `stackSave()`/`stackRestore()`. If no allocator is exported, write the payload into an unused region near the end of the current linear memory buffer rather than low offsets (such as `1024`), which typically hold static data segments:

```javascript
function writeStringToMemory(str) {
  if (!globalThis._wasmInstance || !globalThis._wasmMemory) {
    throw new Error("Wasm instance or memory not captured.");
  }
  const encoded = new TextEncoder().encode(str);
  const exports = globalThis._wasmInstance.exports;
  const size = encoded.length + 1;
  const malloc = exports.malloc || exports._malloc;

  let ptr;

  if (typeof malloc === "function") {
    ptr = malloc(size);
  } else if (typeof exports.__wbindgen_malloc === "function") {
    ptr = exports.__wbindgen_malloc(size, 1); // (size, alignment)
  } else if (typeof exports._emscripten_stack_alloc === "function") {
    // Stack memory: call stackSave() before and stackRestore() after the target call.
    ptr = exports._emscripten_stack_alloc(size);
  } else {
    // Fallback: Write near the end of the current linear memory buffer.
    // Confirm the region is zero/unused in the Memory Inspector first.
    ptr = globalThis._wasmMemory.buffer.byteLength - (encoded.length + 64);
  }

  // Create the TypedArray AFTER allocation, as memory.grow detaches old buffers.
  const memory = new Uint8Array(globalThis._wasmMemory.buffer);
  memory.set(encoded, ptr);
  memory[ptr + encoded.length] = 0; // Null terminator for C-ABI strings

  return { ptr, len: encoded.length };
}

// Example: Invoke an exported validation routine with a crafted payload.
// Argument conventions depend on the target Application Binary Interface (ABI):
// C/C++ exports typically take (ptr), whereas Rust/Go exports often take (ptr, len).
const tokenPayload = writeStringToMemory("admin_test_token");
const isAuthorized = globalThis._wasmInstance.exports.verify_token(tokenPayload.ptr);
console.log("Validation output:", isAuthorized);
```

### Bytecode Execution Debugging

Modern browsers automatically disassemble loaded WebAssembly binaries into WAT for runtime debugging:

1. In DevTools, open the **Sources** tab.
2. Locate the loaded module under the `wasm://` scheme or host domain tree.
3. Review the disassembled instruction listing (`call`, `i32.load`, `local.get`, `br_if`).
4. Click on a line number to set a breakpoint at critical branching or validation points.
5. Trigger the application flow:
   - When execution halts, inspect the **Scope** pane to observe the operand stack, local variables, global variables, and linear memory references.
   - Use **Step Over** (`F10`) and **Step Into** (`F11`) to trace conditional execution branches.

Note on Debugging With Attributed Record Formats (DWARF) metadata: If the target module retains DWARF symbols (see [WebAssembly Reconnaissance (WSTG-WASM-01)](01-WebAssembly_Reconnaissance.md)), install the [C/C++ DevTools Support (DWARF)](https://chromewebstore.google.com/detail/cc++-devtools-support-dwa/pdcpmagijalfljmkmjngeonclgbbannb) browser extension to step through original C, C++, or Rust source files alongside the disassembled WAT view.

### Analysis Notes and Limitations

- Proxy invariant rules: Directly proxying `instance.exports` violates ECMAScript proxy invariants for non-configurable properties. Always clone descriptors into a mutable target object (`Object.assign({}, realObj)`) and cache function wrappers when building hooks around WebAssembly exports.
- Multi-instance and late-bound imports: The example hook stores the most recently instantiated module on `globalThis._wasmInstance` and snapshots `importObject` namespaces at call time. Applications that load multiple Wasm modules concurrently or populate import namespaces asynchronously during dynamic linking require storing instances in an array and proxying the parent import object directly.
- Memory detachment: For non-shared memory, calling `memory.grow` detaches existing `ArrayBuffer` references and cached typed arrays (`Uint8Array`) become zero-length. For shared memory, the old `SharedArrayBuffer` is not detached, but existing views keep their old length and silently miss the new pages. In both cases, re-read `globalThis._wasmMemory.buffer` after any call that may grow memory.
- String encodings and representations: Strings in WebAssembly are not universally null-terminated. While C/C++ modules typically rely on null-terminated strings, modules compiled with Go or Rust represent strings as pointer-plus-length slices without a trailing null byte. Always verify the module's target ABI and calling conventions before reading or writing linear memory.
- Out-of-bounds traps: Passing an address outside the current memory size to a function expecting a valid memory pointer triggers a WebAssembly execution trap (`RuntimeError: memory access out of bounds`), immediately halting execution. An arbitrary in-bounds value reads unrelated data without an error.

## Related Test Cases

- [WebAssembly Reconnaissance (WSTG-WASM-01)](01-WebAssembly_Reconnaissance.md)
- [WebAssembly Static Analysis (WSTG-WASM-02)](02-WebAssembly_Static_Analysis.md)
- [Bypassing Authorization Schema (WSTG-ATHZ-02)](../09-Authorization/02-Bypassing_Authorization_Schema.md)
- [Business Logic Data Validation (WSTG-BUSL-01)](../14-Business_Logic/01-Business_Logic_Data_Validation.md)

## Remediation

- Treat all data crossing the WebAssembly boundary as untrusted. Enforce strict input validation, authorization, and business logic checks on the server-side rather than relying on client-side WebAssembly execution.
- Avoid storing sensitive data, such as unencrypted credentials or persistent session tokens, in WebAssembly linear memory longer than necessary. Explicitly zero out memory regions after processing cryptographic material or secrets.

## Tools

- [Chrome DevTools](https://developer.chrome.com/docs/devtools/wasm/) and [Firefox DevTools](https://firefox-source-docs.mozilla.org/devtools-user/) - Native WebAssembly debugging, instruction stepping, and linear memory inspection.
- [C/C++ DevTools Support (DWARF)](https://chromewebstore.google.com/detail/cc++-devtools-support-dwa/pdcpmagijalfljmkmjngeonclgbbannb) - Official Chromium extension enabling DWARF-based source-level debugging inside DevTools.
- [Playwright](https://playwright.dev/) and [Puppeteer](https://pptr.dev/) - Browser automation frameworks providing access to the Chrome DevTools Protocol (`Debugger` and `Runtime` domains) for scriptable testing.
- [ZAP](https://www.zaproxy.org/) and [Burp Suite](https://portswigger.net/burp) - Intercepting HTTP proxies used to inject boundary-logging scripts into responses prior to module execution.
- [Wasabi](https://github.com/danleh/wasabi) - A dynamic analysis framework for WebAssembly, providing a high-level API for binary instrumentation.
- [wasminspect](https://github.com/kateinoigakukun/wasminspect) - An interactive debugger for WebAssembly modules.
- [SeeWasm](https://github.com/PKU-ASAL/SeeWasm) - An automated symbolic execution engine for WebAssembly.

## References

- [Chrome DevTools: Debugging WebAssembly with modern tools](https://developer.chrome.com/docs/devtools/wasm/)
- [Chrome DevTools: Inspecting ArrayBuffers with the Memory Inspector](https://developer.chrome.com/docs/devtools/memory-inspector/)
- [WebAssembly JavaScript Interface (W3C Specification)](https://www.w3.org/TR/wasm-js-api-1/)
- [MDN Web Docs: Working with WebAssembly Memory](https://developer.mozilla.org/en-US/docs/WebAssembly/JavaScript_interface/Memory)
- [ManuMassi/vuln_wasm](https://github.com/ManuMassi/vuln_wasm) - Collection of vulnerable WebAssembly applications (client-side and server-side) built for the study of WebAssembly security.
