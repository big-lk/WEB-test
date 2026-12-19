import { ConceptCasePage } from '../../../components/concept-case-page'
import { caseMetadata } from '../../../lib/case-metadata'

export function generateMetadata() {
  return caseMetadata('smart-oven-timing')
}

export default function OvenStateTimingPage() {
  return <ConceptCasePage id="smart-oven-timing" />
}
