import unittest
from unittest.mock import Mock, patch
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from publish import SITE, channel, ensure_new, validate, verify, digest, save

class Tests(unittest.TestCase):
    def setUp(self):
        self.api=Mock()
        self.api.channels.return_value.list.return_value.execute.return_value={'items':[
            {'id':'expected','snippet':{'title':'Soul of Songs'},
             'contentDetails':{'relatedPlaylists':{'uploads':'UU'}}}]}
    def test_channel(self):
        self.assertEqual(channel(self.api,'expected'),'UU')
        with self.assertRaises(ValueError): channel(self.api,'personal')
    def test_duplicate(self):
        self.api.playlistItems.return_value.list.return_value.execute.return_value={
            'items':[{'contentDetails':{'videoId':'old'}}]}
        self.api.videos.return_value.list.return_value.execute.return_value={
            'items':[{'id':'old','snippet':{'title':'Other title','description':'SoulOfSongs-ID: hurt'}}]}
        with self.assertRaisesRegex(ValueError,'duplicado'): ensure_new(self.api,'UU','Hurt','SoulOfSongs-ID: hurt',None)
        ensure_new(self.api,'UU','Fast Car','SoulOfSongs-ID: fast-car',None)
    def test_verification(self):
        row={'snippet':{'channelId':'expected'},'status':{'privacyStatus':'public','uploadStatus':'uploaded'}}
        self.api.videos.return_value.list.return_value.execute.return_value={'items':[row]}
        self.assertIsNone(verify(self.api,'expected','abc'))
        row['status']['uploadStatus']='processed'
        self.assertEqual(verify(self.api,'expected','abc'),'https://www.youtube.com/watch?v=abc')
    def test_manifest(self):
        with TemporaryDirectory() as d:
            base=Path(d)
            video=base/'episode.mp4'; video.write_bytes(b'example')
            m={'slug':'hurt','title':'Hurt','description':SITE+' https://example.com/source',
               'source_urls':['https://example.com/source'],'tags':['Hurt'],'video':video.name,
               'sha256':digest(video),'qa_passed':True,'contains_synthetic_media':False,'made_for_kids':False}
            path=base/'episode.json'; save(path,m)
            probe={'streams':[{'codec_type':'video','width':1080,'height':1920,'codec_name':'h264'},
                              {'codec_type':'audio','codec_name':'aac'}],
                   'format':{'duration':'65'}}
            with patch('publish.subprocess.check_output',return_value=json.dumps(probe)):
                self.assertEqual(validate(path)[2],'SoulOfSongs-ID: hurt')
                probe['streams'][0]['width']=1920
            with patch('publish.subprocess.check_output',return_value=json.dumps(probe)):
                with self.assertRaisesRegex(ValueError,'1080'): validate(path)
            video.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'cambiado'): validate(path)

if __name__=='__main__': unittest.main()
