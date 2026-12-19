import { ConceptCasePage } from '../../../components/concept-case-page'
import { caseMetadata } from '../../../lib/case-metadata'

export function generateMetadata() {
  return caseMetadata('co-creative-ai-training')
}

export default function AiJudgementPage() {
  return <ConceptCasePage id="co-creative-ai-training" />
}
