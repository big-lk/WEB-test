import { ConceptCasePage } from '../../../components/concept-case-page'
import { caseMetadata } from '../../../lib/case-metadata'

export function generateMetadata() {
  return caseMetadata('factory-planning')
}

export default function FactoryPlanningPage() {
  return <ConceptCasePage id="factory-planning" />
}
