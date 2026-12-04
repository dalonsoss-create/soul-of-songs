import concurrent.futures
import copy
import threading
import unittest
from unittest.mock import patch
import urllib.error
import research as r

def empty():
    return dict(jobs={},alerts=[],catalog={},requests={})

class Engine(unittest.TestCase):
    def test_contention(self):
        lock=threading.Lock()
        data={"head":"0","files":{"0":empty()},"trees":{},"commits":{}}
        def git(path,body=None,method=None):
            with lock:
                if path=="/git/ref/heads/main":return {"object":{"sha":data["head"]}}
                if path.startswith("/git/commits/"):return {"tree":{"sha":path.split("/")[-1]}}
                if path=="/git/trees":
                    import json
                    key=str(len(data["trees"])+1);data["trees"][key]=json.loads(body["tree"][0]["content"]);return {"sha":key}
                if path=="/git/commits":
                    key=body["tree"];data["commits"][key]=body["parents"][0];return {"sha":key}
                if path=="/git/refs/heads/main":
                    key=body["sha"]
                    if data["head"]!=data["commits"][key]:raise urllib.error.HTTPError("",422,"conflict",{},None)
                    data["head"]=key;data["files"][key]=data["trees"][key];return {}
                raise AssertionError(path)
        # 500 cents of prepaid credit leaves room for just two $2.25 reservations.
        ids=["same","same","same","another","third","another","fourth"]
        def worker(arg):
            i,work=arg
            def edit(state,head):
                r.reserve(state,work,str(i),i,"today",500,600)
                return {},True
            try:return r.atomic(edit)
            except r.Stop:return False
        with patch.object(r,"gh",git),patch.object(r,"load_file",lambda path,head:copy.deepcopy(data["files"][head])):
            with concurrent.futures.ThreadPoolExecutor(7) as pool:success=list(pool.map(worker,enumerate(ids)))
        final=data["files"][data["head"]]
        self.assertEqual(sum(success),2)
        self.assertEqual(len(final["jobs"]),2)
        self.assertLessEqual(r.used(final),500*9500)
    def test_alerts(self):
        s=empty();s["purchase"]=[2500,3000]
        for amount,expected in [(12500000,[50]),(20000000,[80]),(22500000,[90]),(22500000,[])]:
            s["jobs"]={"work":{"amount":amount}}
            self.assertEqual(r.alerts(s),expected)
    def test_no_unknown_cost_refund(self):
        self.assertEqual(r.account_cost({}),r.RESERVE)
    def test_incomplete_story(self):
        with self.assertRaises(r.Stop):r.validated({"status":"incomplete"},{"work":"sample"})
    def test_old_catalog(self):
        self.assertEqual(r.existing_editorial({"title":"Let It Be","credits":[["writer","Paul McCartney"]]}),"let-it-be.html")
    def test_source_invention(self):
        import json
        doc={"status":"ok","autoría":"Autor","credit_url":"https://inventada.example"}
        with self.assertRaises(r.Stop):
            r.validated({"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":json.dumps(doc)}]}]},{"work":"sample"})
    def test_zero_allowed_without_receipt(self):
        with patch.dict(r.os.environ,{},clear=True),self.assertRaises(r.Stop):r.limits()
    def test_another_purchase_blocked(self):
        s=empty();s["purchase"]=[500,600]
        with self.assertRaises(r.Stop):r.reserve(s,"x","u",1,"today",1000,1200)
    def test_verified_audio(self):
        with patch.object(r,"call",return_value={"results":[{"artistName":"Otro","trackName":"Hurt","trackId":123,"trackViewUrl":"https://music.apple.com/us/song/123"}]}):
            self.assertIsNone(r.apple("Hurt","Johnny Cash"))
if __name__=="__main__":unittest.main()
