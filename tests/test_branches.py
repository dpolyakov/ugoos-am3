import hashlib
import io
import subprocess
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts import pin_branches as pins


class Branches(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stderr(io.StringIO()))
        self.enterContext(redirect_stdout(io.StringIO()))

    def test_exact(self):
        ref = 'refs/heads/main'
        sha = 'a' * 40
        line = f'{sha}\t{ref}\n'
        self.assertEqual(pins.parse_refs(line, {ref}), {ref: sha})
        for bad in ['', line * 2, line.replace('heads', 'tags'),
                    line.replace(sha, '0' * 40), line.replace(sha, 'aaa'),
                    line.replace('main', 'main-old')]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                pins.parse_refs(bad, {ref})

    def test_budget(self):
        calls = []

        def query(name, refs):
            calls.append(name)
            if name == 'a':
                raise ValueError('missing')
            return {'main': 'b' * 40}

        result = pins.resolve({'a': ['main'], 'b': ['main'], 'c': ['main']}, 2, query)
        self.assertEqual(calls, ['a', 'b'])
        self.assertEqual(result, {'b': {'main': 'b' * 40}})

    def test_inheritance(self):
        root = ET.fromstring('''<manifest>
          <remote name="github" fetch=".."/>
          <remote name="aosp" revision="refs/tags/t"/>
          <default remote="github" revision="refs/heads/base"/>
          <project name="LineageOS/a" path="x"/>
          <project name="LineageOS/a" path="y" revision="main"/>
          <project name="android" remote="aosp"/>
          <project name="local" revision="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"/>
        </manifest>''')
        self.assertEqual(pins.inventory([root]), {'LineageOS/a': {
            'refs/heads/base': {'x': 'refs/heads/base'}, 'refs/heads/main': {'y': 'main'}}})

    def test_overlay(self):
        plan = {'LineageOS/a': {'refs/heads/main': {'x': 'main'},
                                'refs/heads/base': {'y': 'refs/heads/base'}}}
        result = {'LineageOS/a': {'refs/heads/main': 'a' * 40, 'refs/heads/base': 'b' * 40}}
        data = pins.overlay(plan, result)
        rows = ET.fromstring(data).findall('extend-project')
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1].attrib, {'name': 'LineageOS/a', 'path': 'x',
                         'revision': 'a' * 40, 'upstream': 'refs/heads/main',
                         'dest-branch': 'main', 'base-rev': 'main'})
        pins.verify(plan, data)
        for bad in [data.replace('path="x"', 'path="y"'), data.replace('main', 'foo'),
                    data.replace('a' * 40, '0' * 40), '<manifest/>']:
            with self.assertRaises(ValueError):
                pins.verify(plan, bad)
        del result['LineageOS/a']['refs/heads/base']
        with self.assertRaises(ValueError):
            pins.overlay(plan, result)

    def test_retry_only_with_budget(self):
        calls = []

        def lookup(name, refs):
            calls.append(name)
            if len(calls) == 1:
                raise subprocess.TimeoutExpired('git', 20)
            return {'main': 'a' * 40}

        result = pins.resolve({'a': ['main']}, 2, lookup)
        self.assertIn('a', result)
        self.assertEqual(calls, ['a', 'a'])

    def test_partial_run_writes_nothing(self):
        plan = {f'LineageOS/{n}': {'refs/heads/main': {n: 'main'}} for n in 'ab'}
        with TemporaryDirectory() as tmp, patch.object(pins, 'load', return_value=plan), \
                patch.object(pins, 'query', return_value={'refs/heads/main': 'a' * 40}) as lookup:
            output = Path(tmp) / 'candidate.xml'
            pins.main([tmp])
            lookup.assert_not_called()
            with self.assertRaises(ValueError):
                pins.main([tmp, '--online', str(output), '--limit', '1'])
            self.assertFalse(output.exists())
            lookup.assert_called_once()
            pins.main([tmp, '--online', str(output), '--limit', '2'])
            pins.main([tmp, '--verify', str(output)])
            self.assertEqual(lookup.call_count, 3)

    def test_committed_snapshot(self):
        path = Path('manifests/lineage-branches.xml')
        data = path.read_bytes()
        checksum = f'{hashlib.sha256(data).hexdigest()}  {path}'
        self.assertIn(checksum, Path('manifests/SHA256SUMS').read_text().splitlines())
        rows = ET.fromstring(data).findall('extend-project')
        self.assertEqual(len(rows), 286)
        self.assertEqual(len({p.attrib['path'] for p in rows}), 286)
        self.assertEqual(len({p.attrib['name'] for p in rows}), 251)
        self.assertTrue(all(p.attrib['upstream'].startswith('refs/heads/') for p in rows))

    def test_bad_base_stops_before_query(self):
        with TemporaryDirectory() as tmp, patch.object(pins, 'query') as lookup:
            (Path(tmp) / 'default.xml').write_text('<manifest/>')
            with self.assertRaisesRegex(ValueError, 'wrong base XML'):
                pins.main([tmp, '--online', str(Path(tmp) / 'candidate.xml'), '--limit', '1'])
            lookup.assert_not_called()

    def test_rate_limit_stops_immediately(self):
        lookup = unittest.mock.Mock(side_effect=subprocess.CalledProcessError(
            128, 'git', stderr='HTTP 429'))
        self.assertEqual(pins.resolve({'a': [], 'b': []}, 3, lookup), {})
        lookup.assert_called_once()
