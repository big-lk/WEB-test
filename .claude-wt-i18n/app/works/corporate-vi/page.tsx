import { ConceptCasePage } from '../../../components/concept-case-page'
import { caseMetadata } from '../../../lib/case-metadata'

export function generateMetadata() {
  return caseMetadata('corporate-vi')
}

export default function CorporateViPage() {
  return <ConceptCasePage id="corporate-vi" />
}
