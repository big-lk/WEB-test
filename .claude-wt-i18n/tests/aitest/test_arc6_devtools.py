"""Offline tests for batch identity auditing and recorded UI responses."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.aitest_analysis.audit_arc6_runs import audit
from tools.aitest_analysis.serve_arc6_replay import replay_response


class DevtoolTests(unittest.TestCase):
    def fixture(self, model='claude-haiku-5-5'):
        return {'P1|cx|act': {'done': True, 'turns': [dict(t=i, model=model, arc6={'revision':'cx10'}) for i in range(1,7)]}}

    def test_wrong_provider_model_is_not_a_comparable_batch(self):
        result=audit(self.fixture('gpt-6-luna'),'claude-haiku-5-5')
        self.assertFalse(result['recorded_fields_passed'])
        self.assertEqual(len(result['errors']),6)

    def test_missing_recorded_model_is_not_assumed_to_match_request(self):
        data=self.fixture(); data['P1|cx|act']['turns'][0].pop('model')
        self.assertFalse(audit(data,'claude-haiku-5-5')['recorded_fields_passed'])

    def test_complete_matching_model_and_revision_pass_with_analysis_limit(self):
        result=audit(self.fixture(),'claude-haiku-5-5','cx10')
        self.assertTrue(result['recorded_fields_passed'])
        self.assertEqual(result['complete'],1)
        self.assertEqual(result['analysis_model_unrecorded_turns'],6)
        self.assertFalse(result['dialogue_analysis_models_verified'])
        self.assertFalse(audit(self.fixture(),'claude-haiku-5-5','cx9')['recorded_fields_passed'])

    def test_incomplete_runs_are_counted_not_hidden(self):
        data=self.fixture();data['P1|cx|act']['turns'].pop()
        result=audit(data,'claude-haiku-5-5')
        self.assertEqual(result['incomplete'],1)

    def test_full_response_replay_preserves_record_and_marks_render_only(self):
        import copy
        saved=dict(dialogue='保存原文',analysis=dict(criteria=[dict(id='original-id',meaning='本人の原文')]),meta=dict(engine='online',arc6=dict(revision='cx17')))
        record=dict(turns=[dict(t=6,saved_response=saved,render_only=True,source_revision='cx17',limits='display test only')])
        before=copy.deepcopy(record)
        result=replay_response(record,6,'E039')
        self.assertEqual(record,before)
        self.assertEqual(result['analysis'],saved['analysis'])
        self.assertEqual(result['meta']['arc6']['revision'],'cx17')
        self.assertEqual(result['meta']['engine'],'recorded_replay')
        self.assertTrue(result['meta']['replay']['renderOnly'])
        self.assertEqual(result['meta']['replay']['criteriaIds'],'preserved-from-recording')

    def test_replay_keeps_original_text_and_labels_synthetic_ids(self):
        record={'turns':[dict(t=6,ai='本人に聞いてから決めます。',cards=['確認待ち｜相手に確かめてから決めます。'],model='claude-haiku-5-5',arc6={'revision':'cx8'})]}
        response=replay_response(record,6,'old.json:P1')
        self.assertEqual(response['dialogue'],record['turns'][0]['ai'])
        self.assertEqual(response['analysis']['criteria'][0]['meaning'],'相手に確かめてから決めます。')
        self.assertEqual(response['meta']['arc6']['revision'],'cx8')
        self.assertTrue(response['meta']['replay'])
        self.assertEqual(response['meta']['replay']['criteriaIds'],'synthetic-for-display-test')


if __name__=='__main__':unittest.main()
