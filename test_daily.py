import unittest
from unittest.mock import patch
from daily import *

day=dt.date(2026,12,25)
row=(day,'ISRO launches satellite','PIB','https://www.pib.gov.in/test')

class TestDigest(unittest.TestCase):
    def test_date(self):
        now=dt.datetime(2026,12,25,5,17,tzinfo=IST)
        xml=b'<rss><item><title>ISRO</title><pubDate>Thu, 24 Dec 2026 23:00:00 +0000</pubDate><link>https://news.un.org/a</link></item></rss>'
        self.assertEqual(rss(xml,FEEDS['UN News'],now)[0][0],day)
        self.assertFalse(rss(xml,PIB,now))
    def test_filters(self):
        with self.assertRaises(RuntimeError):
            select([(day-dt.timedelta(days=2),*row[1:]),(day,'RBI likely to cut rates',*row[2:])],day)
        self.assertEqual(len(select([row,row],day)),1)
    def test_html(self):
        body=build([row],day)
        self.assertIn('Answer key',body)
        self.assertIn('____ launches',body)
        body=build([(day,'Cabinet approves <script> & new scheme',*row[2:])],day)
        self.assertNotIn('<script>',body)
        self.assertNotIn('Answer key',body)
    @patch.dict(os.environ,dict(GMAIL_USER='a@gmail.com',DIGEST_TO='b@gmail.com',GMAIL_APP_PASSWORD='x'*16))
    @patch('daily.smtplib.SMTP_SSL')
    def test_send(self,smtp):
        with patch('builtins.print'):
            send(build([row],day),day)
        server=smtp.return_value.__enter__.return_value
        server.send_message.assert_called_once()
        self.assertEqual(server.send_message.call_args.args[0]['To'],'b@gmail.com')
