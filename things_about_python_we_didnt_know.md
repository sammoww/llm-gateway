# Things About Python We Didn't Know

A collection of non-obvious Python mechanics, quirks, and memory management facts explained simply.

---

## 1. What is the GIL?

**GIL** stands for **Global Interpreter Lock**.

### What does it do?
It is a rule built into standard Python (CPython) that says:
> **"Only one native thread can execute Python bytecode at any given moment."**

Even if your computer has 8, 16, or 64 CPU cores, standard Python code will only utilize **1 CPU core at a time** for a single Python process.

---

## 2. What Disaster Does the GIL Prevent?

Without the GIL, two CPU cores would attempt to write and update Python data at the exact same millisecond. 

### The Delivery Driver & GPS Analogy:
Think of your CPU as a **Delivery Driver** following a GPS address written on a dashboard note:

```
2 Threads write at once ──> Address torn to 1090 ──> Driver drives to wrong place ──> Emergency Brake (Crash!)
```

1. **Two Threads Write Simultaneously:**
   - Worker A wants the driver to go to `1000 Main Street`.
   - Worker B wants the driver to go to `9000 Beach Road`.
   - Both reach for the dashboard note at the exact same instant.

2. **The "Torn Write" (Address becomes 1090):**
   - Worker A scribbles `10` before Worker B interrupts and scribbles `90`.
   - The address on the note becomes `1090`—a Frankenstein hybrid that neither worker intended.

3. **CPU Touches Invalid Memory:**
   - The driver follows the GPS to `1090`.
   - There is no house there—the road ends at a steep cliff over the ocean (unmapped or forbidden memory).

4. **The Crash (Emergency Handbrake):**
   - The computer's safety system detects the car about to drive off the cliff.
   - It violently pulls the emergency handbrake to prevent system damage.
   - This sudden halt is what we experience as a **Crash** (called a **Segmentation Fault** on Linux/macOS or an **Access Violation** on Windows).

---

## 3. How the GIL Solves It

Python solves this by having **only ONE pen** in the office:
- Worker A takes the pen, writes the full address `1000 Main Street`, and puts the pen down.
- Worker B can only pick up the pen after Worker A finishes.
- **The Result:** The address is never torn, memory is never corrupted, and the program never crashes.
- **The Tradeoff:** Other CPU cores must wait in line ("blocked"), meaning CPU-bound Python threads run on a single core.
