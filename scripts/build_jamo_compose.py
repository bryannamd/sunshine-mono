"""0.5.2: compose NFD Hangul jamo (L V [T], or LV + T) into precomposed syllables.

macOS file names are NFD. CoreText does not normalize, so without GSUB rules
each conjoining jamo is drawn as its own double-width glyph (issue #1).
One ligature lookup is appended to the existing ccmp feature; every other
table, feature and lookup stays as in 0.5.1.
"""
from pathlib import Path
import argparse,json
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.otlLib.builder import buildLigatureSubstSubtable
from build_rounded import digest
import release_sunshine
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'fonts/jamo-compose'
VERSION='0.5.2'


def ligatures(cmap):
    out={}
    for cp in range(0xAC00,0xD7A4):
        i=cp-0xAC00;lead,vowel,final=i//588,i//28%21,i%28
        seq=[cmap[0x1100+lead],cmap[0x1161+vowel]]+([cmap[0x11A7+final]] if final else [])
        out[tuple(seq)]=cmap[cp]
        # Canonically equivalent partial form: LV syllable + trailing jamo.
        if final:out[(cmap[cp-final],cmap[0x11A7+final])]=cmap[cp]
    return out


def add_compose(font,mapping):
    gsub=font['GSUB'].table
    lookup=ot.Lookup();lookup.LookupType=4;lookup.LookupFlag=0
    lookup.SubTable=[buildLigatureSubstSubtable(mapping)];lookup.SubTableCount=1
    gsub.LookupList.Lookup.append(lookup);gsub.LookupList.LookupCount+=1
    # A separate 'hang' script would make CoreText drop calt (Fira ligatures)
    # after Hangul, so append to the existing ccmp that every script shares.
    ccmp=[r.Feature for r in gsub.FeatureList.FeatureRecord if r.FeatureTag=='ccmp']
    assert ccmp
    for f in ccmp:
        f.LookupListIndex.append(gsub.LookupList.LookupCount-1);f.LookupCount+=1


def build():
    OUT.mkdir(parents=True,exist_ok=True);report=[]
    for style in ('Regular','Bold'):
        base=ROOT/f'fonts/releases/0.5.1/SunshineMono-{style}.ttf'
        font=TTFont(base,recalcTimestamp=False);old=TTFont(base);cmap=font.getBestCmap()
        mapping=ligatures(cmap);add_compose(font,mapping)
        path=OUT/f'MMCodingB3-{style}.ttf';font.save(path)
        new=TTFont(path)
        for tag in old.keys():
            if tag in ('GlyphOrder','GSUB'):continue
            if tag=='head':
                # The whole-file checksum necessarily changes with GSUB.
                strip=lambda t:{k:v for k,v in vars(t).items() if k!='checkSumAdjustment'}
                assert strip(old['head'])==strip(new['head']);continue
            assert old.getTableData(tag)==new.getTableData(tag),tag
        # Remove the addition again; the rest must compile to 0.5.1's exact GSUB.
        g=new['GSUB'].table;added=g.LookupList.LookupCount-1
        assert added==old['GSUB'].table.LookupList.LookupCount
        g.LookupList.Lookup.pop();g.LookupList.LookupCount-=1
        for r in g.FeatureList.FeatureRecord:
            if r.FeatureTag=='ccmp':
                assert r.Feature.LookupListIndex.pop()==added;r.Feature.LookupCount-=1
            assert added not in r.Feature.LookupListIndex
        assert new['GSUB'].compile(new)==old.getTableData('GSUB')
        r={'style':style,'ligatures':len(mapping),'feature':'ccmp (shared by all scripts)','other_tables_unchanged':True,
           'existing_features_unchanged':True,'base_sha256':digest(base),'sha256':digest(path)}
        report.append(r);print(style,r,flush=True)
    (OUT/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    (ROOT/'docs/jamo-compose-verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')


def main():
    p=argparse.ArgumentParser();p.add_argument('--build-only',action='store_true');p.add_argument('--from-built',action='store_true');a=p.parse_args()
    if not a.from_built:build()
    if a.build_only:return
    release_sunshine.VERSION=VERSION;release_sunshine.OUT=ROOT/'fonts/releases'/VERSION
    release_sunshine.main(source_dir=OUT,report_path=ROOT/'docs/jamo-compose-release-verification.json',readme_path=ROOT/'docs/jamo-compose.md',extra_licenses=('fira-OFL.txt',),source_description='Iosevka, Source Han Sans, and Fira Code',extra_credit='; Fira Code ligatures by The Fira Code Project Authors')

if __name__=='__main__':main()
