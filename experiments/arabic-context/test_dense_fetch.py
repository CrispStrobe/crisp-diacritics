import io
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import zipfile
import dense_fetch as d

class FetchTests(unittest.TestCase):
    def test_exact_members_and_crc(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("a.txt",b"a"*100)
            z.writestr("b.txt",b"b"*100)
            # Size above the fixed central-directory lookback, using comment.
            z.comment=b"c"*65535
        data=buf.getvalue()
        ranges=[]
        def fetch(url,limit,byte_range,total):
            a,b=byte_range
            self.assertEqual(total,len(data))
            self.assertEqual(limit,b-a+1)
            ranges.append((a,b))
            return data[a:b+1]
        with patch.dict(d.SIZES,{"txt":len(data)}):
            self.assertEqual(d.members("txt",["a.txt"],fetch),{"a.txt":b"a"*100})
            self.assertGreaterEqual(len(ranges),3)
            with self.assertRaises(ValueError):
                d.members("txt",["missing"],fetch)

    def test_cache_integrity(self):
        p={"hash":d.digest(b"abc"),"bytes":3}
        with tempfile.TemporaryDirectory() as root:
            dest=Path(root)
            d.write(dest,p,b"abc")
            d.write(dest,p,b"abc")
            with self.assertRaises(ValueError):
                d.write(dest,p,b"bad")
            (dest/p["hash"]).write_bytes(b"bad")
            with self.assertRaises(ValueError):
                d.write(dest,p,b"abc")

if __name__=="__main__":
    unittest.main()
