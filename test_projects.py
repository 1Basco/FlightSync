import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

import numpy as np

from layouts import SIZES, MODES
from resolve_xml import projects
from som import match


class Projects(unittest.TestCase):
    def test_audio_lag(self):
        a = np.random.default_rng(12).normal(size=4200)
        self.assertEqual(match(a,a[180:])["lag"],180)
        self.assertEqual(match(a[180:],a)["lag"],-180)
        self.assertIsNone(match(a,np.zeros_like(a)))

    def test_layouts(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp).resolve()
            job = {"folder":"Voo_001","frames":300,"tracks":{
                k:dict(files=[str(out/(k+".mp4"))], skip=0) for k in ("HD","DVR")}}
            def metadata(path):
                return dict(width=1440 if path.endswith("HD.mp4") else 1920,
                            height=1080,duration="10",r_frame_rate="60"),None
            with patch("resolve_xml.probe",side_effect=metadata):
                for ratio in SIZES:
                    projects(out,[job],"Todos",ratio,"Stickcam")
            self.assertEqual(len(list(out.rglob("*.fcpxml"))),len(SIZES)*len(MODES)*2)
            for path in out.glob("*.fcpxml"):
                root = ET.parse(path)
                fmt = root.find("./resources/format")
                ratio = path.stem.split("_")[-2].replace("x",":")
                self.assertEqual((int(fmt.get("width")),int(fmt.get("height"))),SIZES[ratio])
                transforms = root.findall(".//adjust-transform")
                if "_Sync_" in path.name:
                    self.assertFalse(transforms)
                    continue
                first,second = [list(map(float,t.get("position").split())) for t in transforms]
                if "_Stack_" in path.name:
                    self.assertGreater(first[1],0)
                    self.assertLess(second[1],0)
                elif "_PiP_" in path.name:
                    self.assertEqual(first,[0,0])
                    self.assertGreater(second[0],0)
                    self.assertLess(second[1],0)
                else:
                    self.assertLess(first[0],0)
                    self.assertGreater(second[0],0)
