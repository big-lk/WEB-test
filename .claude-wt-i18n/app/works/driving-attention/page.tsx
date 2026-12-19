import { ConceptCasePage } from '../../../components/concept-case-page'
import { caseMetadata } from '../../../lib/case-metadata'

export function generateMetadata() {
  return caseMetadata('transparent-driving-hud')
}

export default function DrivingAttentionPage() {
  return <ConceptCasePage id="transparent-driving-hud" />
}
