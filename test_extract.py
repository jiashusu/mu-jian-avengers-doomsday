import unittest,tempfile,subprocess
from pathlib import Path
from merge import stamp,merge,save
from extract import embedded
class Extraction(unittest.TestCase):
    def test_precision(self):
        self.assertEqual(stamp(3599.9997),'01:00:00,000')
        self.assertEqual(stamp(3601.033333),'01:00:01,033')
    def test_vote_and_gaps(self):
        r=merge([(0,0,'这是字幕测试'),(.1,.2,'这是字暮测试'),(.3,.4,'这是字幕测试'),(.7,.8,''),(.9,1,'这是字幕测试'),(2,2,''),(5,5,'这是字幕测试'),(7,7,'')])
        self.assertEqual([i[:3] for i in r],[[0,2,'这是字幕测试'],[5,7,'这是字幕测试']])
    def test_mp4(self):
        with tempfile.TemporaryDirectory() as d:
            s=Path(d)/'a.srt';m=s.with_suffix('.mp4')
            save([(0,2.45,'你好'),(2.45,4,'你好'),(5,7,'再见')],s)
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=320x180:d=8','-i',s,'-c:v','libx264','-c:s','mov_text','-metadata:s:s:0','language=zho',m],check=True)
            subprocess.run(['python3','extract.py',m],check=True)
            self.assertEqual(m.with_suffix('.zh.srt').read_text(),'1\n00:00:00,000 --> 00:00:04,000\n你好\n\n2\n00:00:05,000 --> 00:00:07,000\n再见\n\n')
if __name__=='__main__':unittest.main()
