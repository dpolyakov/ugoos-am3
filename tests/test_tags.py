import hashlib
import io
import json
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from scripts import pin_branches as pins, pin_tags as tags


TAG = 'refs/tags/android-13.0.0_r75'
SHA = 'a' * 40


class Tags(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(io.StringIO()))
        self.enterContext(redirect_stderr(io.StringIO()))

    def test_inheritance(self):
        root = ET.fromstring(f'''<manifest>
          <remote name="aosp" fetch="https://android.googlesource.com" revision="{TAG}"/>
          <default remote="aosp" revision="main"/>
          <project name="device/common" path="x"/>
          <project name="device/common" path="y" revision="{TAG}0"/>
        </manifest>''')
        self.assertEqual(pins.inventory([root], tags=True), {'device/common': {
            TAG: {'x': TAG}, TAG+'0': {'y': TAG+'0'}}})
        root[0].set('fetch', 'https://example.com')
        with self.assertRaises(ValueError):
            pins.inventory([root], tags=True)

    def test_only_commit(self):
        data = dict(commit=SHA, tree='b'*40, parents=[])
        self.assertEqual(tags.commit(b")]}'\n" + json.dumps({'log': [data]}).encode()), SHA)
        for rows in [[], [data, data]]:
            with self.assertRaises(ValueError):
                tags.commit(b")]}'\n" + json.dumps({'log': rows}).encode())
        for bad in [dict(object=SHA), dict(commit=SHA), dict(data, commit='0'*40),
                    dict(data, commit='abc')]:
            with self.assertRaises(ValueError):
                tags.commit(b")]}'\n" + json.dumps({'log': [bad]}).encode())
        with self.assertRaises(ValueError):
            tags.commit(json.dumps({'log': [data]}).encode())

    @patch('time.sleep')
    def test_resume(self, sleep):
        plan = {n: {TAG: {n: TAG}} for n in ('a', 'b')}
        with TemporaryDirectory() as tmp:
            cache = Path(tmp) / 'cache'
            query = Mock(return_value=SHA)
            with self.assertRaises(ValueError):
                pins.overlay(plan, tags.resolve(plan, cache, 1, query))
            query.assert_called_once_with('a', TAG)
            query.reset_mock()
            data = pins.overlay(plan, tags.resolve(plan, cache, 1, query))
            query.assert_called_once_with('b', TAG)
            pins.verify(plan, data)
            self.assertEqual(ET.fromstring(data)[0].get('base-rev'), TAG)
            self.assertEqual(ET.fromstring(data)[0].get('upstream'), TAG)

    @patch('time.sleep')
    def test_stop(self, sleep):
        with TemporaryDirectory() as tmp:
            plan = {n: {TAG: {n: TAG}} for n in ('a', 'b')}
            for error, count in [(TimeoutError(), 3), (ValueError('429'), 1)]:
                query = Mock(side_effect=error)
                with self.assertRaises((ValueError, TimeoutError)):
                    tags.resolve(plan, Path(tmp)/'cache', 10, query)
                self.assertEqual(query.call_count, count)

    @patch.object(pins, 'load', return_value={n: {TAG: {n: TAG}} for n in ('a', 'b')})
    @patch.object(tags, 'query', return_value=SHA)
    def test_cli(self, query, load):
        with TemporaryDirectory() as tmp:
            output = str(Path(tmp) / 'candidate.xml')
            args = [tmp, '--online', output, '--limit', '1', '--cache', tmp]
            tags.main([tmp])
            query.assert_not_called()
            with self.assertRaises(ValueError):
                tags.main(args)
            self.assertFalse(Path(output).exists())
            tags.main(args)
            tags.main([tmp, '--verify', output])
            self.assertEqual(query.call_count, 2)
            with self.assertRaises(ValueError):
                tags.main(args)

    @patch('http.client.HTTPSConnection')
    def test_exact_url_and_status(self, https):
        connection = https.return_value
        response = connection.getresponse.return_value
        response.status = 200
        response.read.return_value = b")]}'\n" + json.dumps({
            'log': [{'commit': SHA, 'tree': 'b' * 40, 'parents': []}]}).encode()
        self.assertEqual(tags.query('device/common', TAG), SHA)
        https.assert_called_once_with('android.googlesource.com', timeout=20)
        connection.request.assert_called_once_with('GET', f'/device/common/+log/{TAG}?format=JSON&n=1')
        connection.close.assert_called_once()
        for status in (301, 403, 404, 429, 503):
            response.status = status
            response.getheader.return_value = '120'
            with self.assertRaises(ValueError):
                tags.query('device/common', TAG)
        response.getheader.return_value = None
        with self.assertRaises(ConnectionError):
            tags.query('device/common', TAG)

    def test_corrupt_checkpoint(self):
        with TemporaryDirectory() as tmp:
            cache = Path(tmp)
            plan = {'a': {TAG: {'a': TAG}}}
            tags.resolve(plan, cache, 1, Mock(return_value=SHA))
            path, = cache.rglob('*.txt')
            path.write_text(f'{SHA}\t{TAG}0\n')
            query = Mock()
            with self.assertRaises(ValueError):
                tags.resolve(plan, cache, 1, query)
            query.assert_not_called()

    def test_duplicate_commit(self):
        raw = b")]}'\n" + (f'{{"commit":"{SHA}","tree":"{SHA}",'
                           f'"parents":[],"commit":"{SHA}"}}').encode()
        with self.assertRaises(ValueError):
            tags.commit(raw)

    def test_committed_overlay(self):
        path = Path('manifests/aosp-tags.xml')
        data = path.read_bytes()
        checksum = f'{hashlib.sha256(data).hexdigest()}  {path}'
        self.assertIn(checksum, Path('manifests/SHA256SUMS').read_text().splitlines())
        rows = ET.fromstring(data).findall('extend-project')
        self.assertEqual(len(rows), 967)
        self.assertEqual(len({p.attrib['path'] for p in rows}), 967)
        self.assertEqual(Counter(p.attrib['upstream'] for p in rows), {
            TAG: 930, 'refs/tags/android-13.0.0_r0.117': 36, 'refs/tags/android-11.0.0_r46': 1})
        # Independently peeled with git ls-remote <url> <ref> '<ref>^{}'.
        commits = {p.attrib['name']: p.attrib['revision'] for p in rows}
        self.assertEqual(commits['device/common'], 'a9757e7e42dcdc40776b9961ec092095ad96e973')
        self.assertEqual(commits['kernel/devices/google/bluejay'],
                         'd2fab8bb5539bbcc376b086a51aee964578d7e0a')
        self.assertEqual(commits['platform/external/tinyxml'],
                         '30b01f5b6ece6c5204d46f6b2ea90745dbc69826')
        self.assertEqual(commits['platform/tools/adt/idea'],
                         'c912acef40f5e6df30dc0498df1c43f827e14dec')
