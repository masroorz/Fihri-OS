#!/usr/bin/env python3
import gzip
import hashlib
import importlib.util
import os
import pathlib
import runpy
import tempfile
import unittest
import yaml

D = pathlib.Path(__file__).resolve().parent
REPO = D.parents[2]
POOL = REPO / 'apt-repo/apps-pool'


def load(path, name):
    spec = importlib.util.spec_from_loader(name, importlib.machinery.SourceFileLoader(name, str(path)))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class StoreTests(unittest.TestCase):
    def test_native_recipe_and_existing_recipe(self):
        mod = load(D / 'fihri-dep11', 'dep11_test')
        with open(D / 'catalog/apps/glabels.yml') as fh:
            recipe = yaml.safe_load(fh)
        with tempfile.TemporaryDirectory() as temp:
            doc = mod.emit_app(recipe, str(POOL), temp, {}, {})
        self.assertIn('ID: glabels-3.0.desktop', doc)
        self.assertIn('Package: glabels\n', doc)
        self.assertNotIn('Package: fihri-glabels', doc)
        self.assertIn('ProjectLicense: GPL-3.0+', doc)
        with open('/home/ubuntu/fihri-smart-store/catalog/apps/qview.yml') as fh:
            q = yaml.safe_load(fh)
        with tempfile.TemporaryDirectory() as temp:
            old = mod.emit_app(q, str(POOL), temp, {}, {})
        self.assertIn('Package: fihri-qview\n', old)

    def test_generated_catalog_installs_native_glabels(self):
        out = D / 'out/dep11-test'
        os.environ['FIHRI_SMART_STORE_CATALOG'] = '/home/ubuntu/fihri-smart-store/catalog/apps'
        os.environ['FIHRI_SMART_STORE_ASSETS'] = '/home/ubuntu/fihri-smart-store/catalog/assets'
        import subprocess
        subprocess.run(['python3', str(D / 'fihri-dep11'), str(POOL), str(out)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        updater = runpy.run_path('/home/ubuntu/fihri-os-src/modules/update-center/usr/local/bin/canlinux-updater',
                                 run_name='updater_test')
        parsed = updater['read_appstream_cache'](str(out / 'Components-amd64.yml.gz'))
        self.assertEqual(parsed['glabels']['name'], 'gLabels Label Designer')
        self.assertEqual(parsed['glabels']['desktop'], 'glabels-3.0.desktop')
        rows = [('glabels', None, '3.4.1-4build3', False, 0)]
        plan = updater['plan_appstore_section'](rows, parsed)
        self.assertEqual(plan[0]['appstore'],
                         ('glabels', 'gLabels Label Designer', 'None', '3.4.1-4build3'))
        self.assertTrue(plan[0]['checked'])
        for size in (48, 64):
            import tarfile
            with tarfile.open(out / f'icons-{size}x{size}.tar') as tf:
                self.assertIn('glabels-3.0.png', tf.getnames())

    def test_upstream_sources_match_dsc(self):
        for directory in (D / 'upstream').iterdir():
            if not directory.is_dir():
                continue
            dsc = next(directory.glob('*.dsc'))
            lines = dsc.read_text().splitlines()
            start = lines.index('Checksums-Sha256:') + 1
            for line in lines[start:]:
                if not line.startswith(' '):
                    break
                digest, size, name = line.split()
                path = directory / name
                self.assertTrue(path.is_file(), path)
                self.assertEqual(int(size), path.stat().st_size)
                self.assertEqual(digest, hashlib.sha256(path.read_bytes()).hexdigest())

    def test_binary_payload_hashes(self):
        expected = {
            'glabels_3.4.1-4build3_amd64.deb': '3a8d8d5bc2f2fb87830ebfd846eb3555856fb93f9ea76b4271bba79a40539a0a',
            'glabels-data_3.4.1-4build3_all.deb': 'e70727b00bd461cec8c8cd9818e0679b1a51f159423e8872655b50feca0a31f1',
            'barcode_0.99-7_amd64.deb': 'cfda4a63c84333f24a72d43ceec5f0a29af27841d21e4a501a6382fb18a0f336',
            'libiec16022-0_0.2.7-1_amd64.deb': '0b511808736cd057cb317bc5b0ec99154169e7a849f7f5778d36c578bdb22b0d',
        }
        for name, digest in expected.items():
            self.assertEqual(hashlib.sha256((POOL / 'glabels' / name).read_bytes()).hexdigest(), digest)


if __name__ == '__main__':
    unittest.main(verbosity=2)
