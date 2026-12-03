# Serial-Port-Device-Testing

The Serial Port is for testing Ports and to Setup and Identifying Devices.

## Serial Port Device Editor

`device_editor.py` edits a `devices.json` catalog (sample file in this repo). It was moved from [EricjG/03_Serial_Port](https://github.com/EricjG/03_Serial_Port) branch `cursor/empty-port-list-ui-53bd`.

```bash
python device_editor.py
```

Run it from this directory so it opens `devices.json`. The window title is **Serial Port Device Editor**.

### Old `devices.json` format — do not use with current Selector files

This editor still reads and writes the **old** `devices.json` format: `commands` (`reset`, `initialize`, `identify`, including init `steps`) and `response`.

[03_Serial_Port PR #22](https://github.com/EricjG/03_Serial_Port/pull/22) changes `devices.json` to a `sequence` format (`power_on`, `hw_init`, `identify`, `power_off`) and adds hardware formats for the Selector's other files. **This editor has not been converted.** Update it to those sequence and hardware formats before using it with the current Selector files. Saving a current Selector `devices.json` with this editor will not preserve `sequence`.
