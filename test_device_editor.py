"""Tests that cover only the Serial Port Device Editor.

Copied from 03_Serial_Port ``test_device_identity.DeviceEditorLoadTests``
on ``cursor/empty-port-list-ui-53bd``. The original file also tested the
Selector; those cases stayed there. ``load_device_file`` is not in this
repo, so the device-count check compares against the raw sample file,
which is what the editor reads.
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

# device_editor imports tkinter at load time. Stub it the same way
# test_device_identity.py did, so these tests never open a window.
sys.modules.setdefault("tkinter", MagicMock())
sys.modules.setdefault("tkinter.ttk", MagicMock())
sys.modules.setdefault("tkinter.font", MagicMock())
sys.modules.setdefault("tkinter.messagebox", MagicMock())

from device_editor import PORT_VID_PID_LABEL, DeviceEditorApp  # noqa: E402
from editor_data import parse_controllers_text  # noqa: E402

ROOT = Path(__file__).resolve().parent
DEVICES_JSON = ROOT / "devices.json"

MB607_WAIT_FOR = "Press CR key for command Debug Mode"
MB607_EXPECT = "Enter Command"

MB607_STEPS_TEXT = "\n".join(
    (
        "wait 10",
        "send \\r",
        "wait 10",
        "send debug\\r",
        "wait 10",
        "send \\r",
        "wait 100",
    )
)


class DeviceEditorLoadTests(unittest.TestCase):
    def _editor(self, path):
        editor = DeviceEditorApp.__new__(DeviceEditorApp)
        editor.json_file = path
        return editor

    def test_load_devices_reads_repo_devices_json(self):
        devices = self._editor(str(DEVICES_JSON)).load_devices()
        self.assertEqual(devices[0]["model"], "SIM7080")
        with open(DEVICES_JSON, encoding="utf-8") as handle:
            expected = json.load(handle)["devices"]
        self.assertEqual(len(devices), len(expected))

    def test_load_device_details_fills_port_vid_pid_from_controllers(self):
        editor = self._editor(str(DEVICES_JSON))
        editor.devices = editor.load_devices()
        editor.device_dropdown = MagicMock()
        editor.device_dropdown.current.return_value = 1  # MB607
        vid_field = MagicMock()
        editor.fields = {
            "Manufacturer": MagicMock(),
            "Model": MagicMock(),
            PORT_VID_PID_LABEL: vid_field,
        }
        editor.load_device_details()
        vid_field.insert.assert_called_with(0, "0x10C4:0xEA60, 0x067B:0x2303")

    def test_load_device_details_sets_append_response_checkbox(self):
        editor = self._editor(str(DEVICES_JSON))
        editor.devices = editor.load_devices()
        editor.device_dropdown = MagicMock()
        editor.device_dropdown.current.return_value = 1  # MB607
        editor.append_response_var = MagicMock()
        editor.fields = {
            "Manufacturer": MagicMock(),
            "Model": MagicMock(),
            PORT_VID_PID_LABEL: MagicMock(),
            "Response Regex": MagicMock(),
        }
        editor.load_device_details()
        editor.append_response_var.set.assert_called_with(True)
        editor.device_dropdown.current.return_value = 0  # SIM7080
        editor.load_device_details()
        editor.append_response_var.set.assert_called_with(False)

    def test_load_device_details_fills_reset_and_initialize_expect(self):
        editor = self._editor(str(DEVICES_JSON))
        editor.devices = editor.load_devices()
        editor.device_dropdown = MagicMock()
        editor.device_dropdown.current.return_value = 1  # MB607
        fields = {
            "Manufacturer": MagicMock(),
            "Model": MagicMock(),
            PORT_VID_PID_LABEL: MagicMock(),
            "Reset Line": MagicMock(),
            "Run State": MagicMock(),
            "Reset State": MagicMock(),
            "Pulse (ms)": MagicMock(),
            "Wait For": MagicMock(),
            "Wait For Regex": MagicMock(),
            "Reset Timeout (ms)": MagicMock(),
            "Initialize Command": MagicMock(),
            "Initialize Pause": MagicMock(),
            "Initialize Expect": MagicMock(),
            "Initialize Timeout": MagicMock(),
            "Initialize Steps": MagicMock(),
            "Identify Command": MagicMock(),
            "Identify Pause": MagicMock(),
            "Response Regex": MagicMock(),
        }
        editor.fields = fields
        editor.append_response_var = MagicMock()
        editor.load_device_details()
        fields["Reset Line"].set.assert_called_with("DTR")
        fields["Run State"].set.assert_called_with("High")
        fields["Reset State"].set.assert_called_with("Low")
        fields["Pulse (ms)"].insert.assert_called_with(0, "100")
        fields["Wait For"].insert.assert_called_with(0, MB607_WAIT_FOR)
        fields["Wait For Regex"].insert.assert_called_with(0, "")
        fields["Reset Timeout (ms)"].insert.assert_called_with(0, "1000")
        fields["Initialize Expect"].insert.assert_called_with(0, MB607_EXPECT)
        fields["Initialize Timeout"].insert.assert_called_with(0, "1000")
        fields["Initialize Steps"].insert.assert_called_with("1.0", MB607_STEPS_TEXT)
        editor.device_dropdown.current.return_value = 0  # SIM7080
        editor.load_device_details()
        fields["Reset Line"].set.assert_called_with("")
        fields["Initialize Expect"].insert.assert_called_with(0, "")
        fields["Initialize Steps"].insert.assert_called_with("1.0", "")

    def test_missing_file_or_key_returns_empty_list(self):
        self.assertEqual(
            self._editor(str(ROOT / "no_such_devices.json")).load_devices(),
            [],
        )
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            with open(path, "w", encoding="utf-8") as out:
                json.dump({}, out)
            self.assertEqual(self._editor(path).load_devices(), [])
        finally:
            os.unlink(path)

    def test_port_vid_pid_field_round_trip(self):
        editor = self._editor(str(DEVICES_JSON))
        editor.fields = {PORT_VID_PID_LABEL: MagicMock()}
        editor.fields[PORT_VID_PID_LABEL].get.return_value = "0403:6001, 10C4"
        devices = editor.load_devices()
        editor.devices = devices
        editor.device_dropdown = MagicMock()
        editor.device_dropdown.current.return_value = 0
        editor.save_devices = MagicMock()
        editor.fields["Manufacturer"] = MagicMock()
        editor.fields["Manufacturer"].get.return_value = devices[0]["manufacturer"]
        editor.fields["Model"] = MagicMock()
        editor.fields["Model"].get.return_value = devices[0]["model"]
        for key in (
            "Baudrate",
            "Parity",
            "Stopbits",
            "Bytesize",
            "Initialize Command",
            "Initialize Pause",
            "Identify Command",
            "Identify Pause",
            "Response Regex",
        ):
            editor.fields[key] = MagicMock()
        editor.fields["Baudrate"].get.return_value = "115200"
        editor.fields["Parity"].get.return_value = "N"
        editor.fields["Stopbits"].get.return_value = "1"
        editor.fields["Bytesize"].get.return_value = "8"
        editor.fields["Initialize Command"].get.return_value = "''"
        editor.fields["Initialize Pause"].get.return_value = "1"
        editor.fields["Initialize Expect"] = MagicMock()
        editor.fields["Initialize Expect"].get.return_value = ""
        editor.fields["Initialize Timeout"] = MagicMock()
        editor.fields["Initialize Timeout"].get.return_value = ""
        editor.fields["Identify Command"].get.return_value = "''"
        editor.fields["Identify Pause"].get.return_value = "1"
        editor.fields["Reset Line"] = MagicMock()
        editor.fields["Reset Line"].get.return_value = ""
        editor.fields["Run State"] = MagicMock()
        editor.fields["Run State"].get.return_value = "High"
        editor.fields["Reset State"] = MagicMock()
        editor.fields["Reset State"].get.return_value = "Low"
        editor.fields["Pulse (ms)"] = MagicMock()
        editor.fields["Pulse (ms)"].get.return_value = ""
        editor.fields["Wait For"] = MagicMock()
        editor.fields["Wait For"].get.return_value = ""
        editor.fields["Wait For Regex"] = MagicMock()
        editor.fields["Wait For Regex"].get.return_value = ""
        editor.fields["Initialize Steps"] = MagicMock()
        editor.fields["Initialize Steps"].get.return_value = ""
        editor.fields["Reset Timeout (ms)"] = MagicMock()
        editor.fields["Reset Timeout (ms)"].get.return_value = ""
        editor.fields["Response Regex"].get.return_value = ""
        editor.append_response_var = MagicMock()
        editor.append_response_var.get.return_value = True
        editor.save_changes()
        self.assertTrue(devices[0]["response"]["append_response"])
        self.assertEqual(
            devices[0]["controllers"],
            parse_controllers_text("0403:6001, 10C4"),
        )
        self.assertNotIn("vendor_ids", devices[0])
        loaded = devices[0]["controllers"]
        self.assertEqual(
            loaded,
            [{"vid": "0x0403", "pid": "0x6001"}, {"vid": "0x10C4"}],
        )

    def test_editor_save_round_trips_flow_control(self):
        folder = Path(tempfile.mkdtemp())
        path = folder / "devices.json"
        try:
            path.write_text(
                json.dumps(
                    {
                        "devices": [
                            {
                                "manufacturer": "A",
                                "model": "DtrBox",
                                "serial_parameters": {"flow_control": "DTR/DSR"},
                            },
                            {
                                "manufacturer": "A",
                                "model": "FullBox",
                                "serial_parameters": {"flow_control": "Full"},
                            },
                            {
                                "manufacturer": "A",
                                "model": "XonBox",
                                "serial_parameters": {"flow_control": "xOff/xOn"},
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )
            editor = self._editor(str(path))
            editor.devices = editor.load_devices()
            by_model = {item["model"]: item for item in editor.devices}
            self.assertEqual(
                by_model["DtrBox"]["serial_parameters"]["flow_control"],
                "DTR/DSR",
            )
            self.assertEqual(
                by_model["FullBox"]["serial_parameters"]["flow_control"],
                "Full",
            )
            self.assertEqual(
                by_model["XonBox"]["serial_parameters"]["flow_control"],
                "xOff/xOn",
            )
            editor.save_devices()
            again = json.loads(path.read_text(encoding="utf-8"))
            saved = {item["model"]: item for item in again["devices"]}
            self.assertEqual(
                saved["DtrBox"]["serial_parameters"]["flow_control"],
                "DTR/DSR",
            )
            self.assertEqual(
                saved["FullBox"]["serial_parameters"]["flow_control"],
                "Full",
            )
            self.assertEqual(
                saved["XonBox"]["serial_parameters"]["flow_control"],
                "xOff/xOn",
            )
        finally:
            if path.exists():
                path.unlink()
            folder.rmdir()


if __name__ == "__main__":
    unittest.main()
