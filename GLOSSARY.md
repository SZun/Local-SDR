# Amateur radio listening

A listener uses a remote receiver to hear a weak or distant station more clearly.

## Language

**Listener**
The person who hears the **target station** on a local radio and wants better reception.

**Target station**
The amateur radio station the **listener** wants to hear, identified by its call sign.

**Transmitting location**
The place from which the **target station** is currently sending its signal.

**Target grid**
The Maidenhead grid square representing the **target station**'s registered location, or a location supplied when lookup fails. It estimates the **transmitting location**.

**Remote SDR**
A software-defined radio receiver accessible over the internet.

**Nearest SDR**
The **remote SDR** geographically closest to the **target grid**'s reference point.
_Avoid_ — local SDR

**Recommended SDR**
The compatible **remote SDR** ranked first for the requested frequency and mode based on availability, distance from the **target grid**, predicted propagation when available, and receiver quality.

**Receiver directory**
A list of **remote SDRs**, their locations and tuning capabilities.

**Availability**
Whether a **remote SDR** is online and has room for another listener. Availability can change after the last check.

**Manual fallback**
A **remote SDR** the **listener** can tune by hand when automatic tuning is unavailable.
