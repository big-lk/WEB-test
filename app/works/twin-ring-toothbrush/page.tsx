import { ConceptCasePage } from '../../../components/concept-case-page'
import { caseMetadata } from '../../../lib/case-metadata'

export function generateMetadata() {
  return caseMetadata('twin-ring-toothbrush')
}

export default function TwinRingToothbrushPage() {
  return <ConceptCasePage id="twin-ring-toothbrush" />
}
