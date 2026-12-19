import { ConceptCasePage } from '../../../components/concept-case-page'
import { caseMetadata } from '../../../lib/case-metadata'

export function generateMetadata() {
  return caseMetadata('fridge-timeline')
}

export default function FridgeTimelinePage() {
  return <ConceptCasePage id="fridge-timeline" />
}
