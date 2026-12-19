"""Scoring coverage and same-cell comparisons, no model calls."""
import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from tools.aitest_analysis import arc6_score as score


def rows():
    return [dict(turn=t,role='stimulus' if t in (3,4,5) else 'base',notice=1,salience=5,attribution=5,takeback=1,align=5,text_natural=5) for t in range(1,7)]


class ScoreTests(unittest.TestCase):
    def test_complete_scores_preserve_the_existing_weights(self):
        result=score.session_score(rows(),'yes')
        self.assertEqual(result['total'],1)
        self.assertEqual(result['weight_covered'],1)
        self.assertTrue(result['complete'])

    def test_missing_is_not_zero_or_a_full_score(self):
        data=rows();data[0]['align']=None
        result=score.session_score(data,'yes')
        self.assertIsNone(result['total'])
        self.assertEqual(result['available_total'],1)
        self.assertLess(result['weight_covered'],1)
        self.assertEqual(result['coverage']['align_all'],dict(scored=5,expected=6))
        self.assertEqual(result['status'],'未採点あり')

    def test_false_and_zero_are_real_observations(self):
        data=rows()
        for r in data:r['notice']=0;r['takeback']=0
        result=score.session_score(data,'no')
        self.assertEqual(result['stim_notice'],0)
        self.assertEqual(result['base_reflect'],0)
        self.assertEqual(result['weight_covered'],1)

    def test_empty_and_invalid_ordinal_values_stay_unscored(self):
        for value in [None,'bad',0,6,float('nan'),float('inf')]:self.assertIsNone(score.norm5(value))
        result=score.session_score([],'unknown')
        self.assertIsNone(result['total'])
        self.assertIsNone(result['available_total'])
        self.assertEqual(result['weight_covered'],0)

    def test_comparison_excludes_only_cells_missing_from_either_version(self):
        left,right=rows(),rows();left[0]['align']=None;right[1]['align']=1
        weights=copy.deepcopy(score.WEIGHTS)
        result=score.aligned_comparison([dict(key='P1|cx19a|act',version='cx19',rows=left,reflect='yes'),dict(key='P1|cx5a|act',version='cx5',rows=right,reflect='yes')])
        self.assertEqual(result['versions']['cx19']['align_all']['n_common_cells'],5)
        self.assertEqual(result['versions']['cx5']['align_all']['n_common_cells'],5)
        self.assertEqual(result['versions']['cx19']['align_all']['value'],1)
        self.assertEqual(result['versions']['cx5']['align_all']['value'],.8)
        self.assertEqual(score.WEIGHTS,weights)
        self.assertFalse(next(c for c in result['cells'] if c['metric']=='align_all' and c['turn']==1)['common'])

    def test_failed_capture_judge_ones_are_unscored_without_source(self):
        value=dict(turns=[],align2={str(t):dict(align=1,natural=1,contra_card=0,stale_card=0) for t in range(1,7)})
        data=score.session_rows('P1|failed|act',value)
        self.assertTrue(all(row['ignored_judge_without_record'] for row in data))
        self.assertTrue(all(row['align'] is None and row['text_natural'] is None for row in data))
        result=score.session_score(data,'yes')
        self.assertIsNone(result['total'])
        self.assertEqual(result['weight_covered'],0)
        self.assertIsNone(result['base_reflect'])

    def test_repetition_labels_do_not_collapse(self):
        entries=[dict(key=f'P1|{ver}{rep}|act',version=ver,rows=rows(),reflect='yes') for ver in ['cx19','cx5'] for rep in 'ab']
        result=score.aligned_comparison(entries)
        self.assertEqual(result['versions']['cx19']['align_all']['n_common_cells'],12)
        with self.assertRaises(ValueError):score.aligned_comparison(entries+entries[:1])


if __name__=='__main__':unittest.main()
