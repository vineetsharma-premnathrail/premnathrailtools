'use client'

import { useRequireApp } from '@/hooks/useAuth'
import { hrApi } from '@/lib/api'
import ModuleSettingsPage from '@/components/shared/ModuleSettingsPage'
import HrNav from '@/components/hr/HrNav'
import SandwichScenarioTester from '@/components/hr/SandwichScenarioTester'
import LateRuleScenarioTester from '@/components/hr/LateRuleScenarioTester'
import HrRulesStatusPanel, { SETTINGS_TOUR_PREFIX } from '@/components/hr/HrRulesStatusPanel'

export default function HrSettingsPage() {
  const { isAuthorized, isLoading } = useRequireApp('hr')
  if (isLoading || !isAuthorized) return null
  return (
    <ModuleSettingsPage title="HR settings" nav={<HrNav />} backHref="/dashboard/hr" tourPrefix={SETTINGS_TOUR_PREFIX}
      load={hrApi.getSettings} save={hrApi.saveSettings} reset={hrApi.resetSetting}
      leadSections={(ctx) => <HrRulesStatusPanel ctx={ctx} />}
      extraSections={(ctx) => (
        <>
          <SandwichScenarioTester ctx={ctx} />
          <LateRuleScenarioTester ctx={ctx} />
        </>
      )} />
  )
}
