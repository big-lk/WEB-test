import { ConceptCasePage } from '../../../components/concept-case-page'
import { caseMetadata } from '../../../lib/case-metadata'

export function generateMetadata() {
  return caseMetadata('alive-energy-link')
}

export default function AliveEnergyLinkPage() {
  return <ConceptCasePage id="alive-energy-link" />
}
