"""Additional disposable checks. Use offline_runner and select only Extra and Metadata.test_race."""
import concurrent.futures, json, tempfile, threading, unittest
from pathlib import Path
import context_storage as c
import test_web_alarm_ordinary_application as app

class Metadata(app.ApplicationTests):
    def test_race(self):
        ws,ch,server,_,read,write,base,root,wid=self.application()
        settings={'compression_threshold_tokens':8020,'answer_tokens':700}
        gate=threading.Barrier(4)
        def select(suffix,body):
            gate.wait(30)
            status,out=self.http(server,'POST',base+suffix,body,write)
            self.assertEqual(status,200)
            self.assertNotIn('raw_seq_reserved',json.dumps(out))
        def rename():
            gate.wait(30)
            c.rename_chat(root,ch,'concurrent')
        self.assertEqual(c.append_raw_message(root,ch,'assistant','seed')['raw_seq'],1)
        # Keep the seed reservation present when model/settings read the card.
        def next_five():
            gate.wait(30)
            for i in range(5):
                self.assertEqual(c.append_raw_message(root,ch,'assistant',str(i))['raw_seq'],i+2)
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            jobs=[pool.submit(select,'/model',dict(model_ref=app.MODEL_ID)),
                  pool.submit(select,'/settings',settings),pool.submit(next_five),pool.submit(rename)]
            for j in jobs: j.result(60)
        meta=json.loads((root/'.ultra/chats'/ch/'metadata.json').read_bytes())
        self.assertEqual((meta['title'],meta['ordinary_chat_model'],meta['ordinary_chat_settings'],
                          meta['raw_seq_reserved']),('concurrent',app.MODEL_ID,settings,6))
        self.assertEqual(c.append_raw_message(root,ch,'user','last')['raw_seq'],7)

class Extra(unittest.TestCase):
    def test_raw_only_rollback_gap_and_late_legacy(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            ch=c.create_chat(root)['chat_id']
            a=c.append_raw_message(root,ch,'system','a')
            b=c.append_raw_message(root,ch,'assistant','b')
            Path(b['path']).unlink()  # restore only the older messages directory
            self.assertEqual(c.append_raw_message(root,ch,'user','c')['raw_seq'],3)
            # Old writer after cutover has no recoverable order relative to numbered publications.
            file=Path(b['path'])
            legacy=json.loads(Path(a['path']).read_bytes())
            legacy.pop('raw_seq')
            legacy.update(message_id=b['message_id'],created_at='2999',original_text='legacy')
            file.write_bytes(c._json_bytes(legacy))
            before=file.read_bytes()
            self.assertEqual(c.append_raw_message(root,ch,'tool','d')['raw_seq'],4)
            self.assertEqual([x['text'] for x in c.read_chat_history_bounded(root,ch)['messages']],
                             ['legacy','a','c','d'])
            self.assertEqual(file.read_bytes(),before)
    def test_escaped_payload_over_display_limit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            ch=c.create_chat(root)['chat_id']
            a=c.append_raw_message(root,ch,'assistant','\x01'*800000)
            self.assertGreater(Path(a['path']).stat().st_size,c.DEFAULT_READ_LIMITS.max_message_bytes)
            meta=Path(a['path']).parents[1]/'metadata.json'
            card=json.loads(meta.read_bytes())
            card.pop('raw_seq_reserved')
            meta.write_bytes(c._json_bytes(card))
            self.assertTrue(c.read_chat_history_bounded(root,ch)['excluded'])
            self.assertEqual(c.append_raw_message(root,ch,'assistant','next')['raw_seq'],2)
    def test_lost_ack_of_metadata_replace(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            ch=c.create_chat(root)['chat_id']
            replace=c._replace_verified
            def uncertain(*args):
                replace(*args)
                raise OSError('synthetic lost acknowledgement')
            with patch.object(c,'_replace_verified',uncertain),self.assertRaises(OSError):
                c.append_raw_message(root,ch,'assistant','failed')
            self.assertEqual(c.load_chat_messages(root,ch),[])
            self.assertEqual(c.append_raw_message(root,ch,'assistant','next')['raw_seq'],2)
