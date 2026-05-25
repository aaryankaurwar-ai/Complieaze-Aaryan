// RcmTablePage.js
import React, { useState } from "react";
import * as XLSX from "xlsx-js-style";
import "./RcmTablePage.css";
import { DataGrid, GridToolbarExport } from "@mui/x-data-grid";

const RcmTablePage = ({ rcm, title }) => {
  const [searchText, setSearchText] = useState("");
  const [documentType, setDocumentType] = useState("SOP");

  if (!rcm) return <div className="rcm-no-data">No RCM data available</div>;

  const { processes = [] } = rcm;

  const tableData = [];
  let riskCounter = 1;
const STEPS_COL_INDEX = 44; 

  const parseRiskType = (riskTypeStr) => {
    const str = (riskTypeStr || "").toLowerCase();
    return {
      financial: str.includes("financial"),
      regulatory: str.includes("regulatory"),
      operational: str.includes("operational"),
      fraud: str.includes("fraud"),
      reputational: str.includes("reputational")
    };
  };

  const parseAssertions = (assertions) => {
    const arr = Array.isArray(assertions) ? assertions : [];
    const joined = arr.join(" ").toLowerCase();
    return {
      completeness: joined.includes("completeness"),
      existence: joined.includes("existence") || joined.includes("occurrence"),
      accuracy: joined.includes("accuracy"),
      valuation: joined.includes("valuation"),
      rights: joined.includes("rights") || joined.includes("obligations"),
      disclosure: joined.includes("disclosure") || joined.includes("presentation")
    };
  };

  processes.forEach((p) => {
    const checklistArray =
      Array.isArray(p.checklist) && p.checklist.length > 0
        ? p.checklist
        : [];
  
    const riskFlags = parseRiskType(p.risk_type);
    const assertionFlags = parseAssertions(p.financial_statement_assertions);
  
    /** 🔥 MERGE ALL STEPS FROM ALL CHECKLISTS */
    const allSteps = checklistArray.flatMap((cl) =>
      Array.isArray(cl.steps) ? cl.steps : []
    );
  
    const combinedSteps = allSteps
      .map((s, i) => `${i + 1}. ${s}`)
      .join("\n");
  
    /** ✅ PUSH ONLY ONE ROW */
    tableData.push({
      process_name: p.process_name || "",
      subprocess_name: p.subprocess_name || "",
      risk_no: riskCounter,
      sr_no: riskCounter,
      control_number: riskCounter,
  
      risk_description: p.risk_description || "",
      likelihood_of_occurrence_score: p.likelihood_of_occurrence_score || "",
      impact_of_occurrence_score: p.impact_of_occurrence_score || "",
      inherent_risk_score: p.inherent_risk_score || "",
      inherent_risk_rating: p.inherent_risk_rating || "",
      risk_type: p.risk_type || "",
  
      financial_risk: riskFlags.financial ? "✓" : "-",
      regulatory_risk: riskFlags.regulatory ? "✓" : "-",
      operational_risk: riskFlags.operational ? "✓" : "-",
      fraud_risk: riskFlags.fraud ? "✓" : "-",
      reputational_risk: riskFlags.reputational ? "✓" : "-",
  
      process_description: p.process_description || "",
      financial_statement_assertions: p.financial_statement_assertions || [],
  
      completeness: assertionFlags.completeness ? "✓" : "-",
      existence: assertionFlags.existence ? "✓" : "-",
      accuracy: assertionFlags.accuracy ? "✓" : "-",
      valuation: assertionFlags.valuation ? "✓" : "-",
      rights: assertionFlags.rights ? "✓" : "-",
      disclosure: assertionFlags.disclosure ? "✓" : "-",
  
      control_description: [p.control_description || ""],
      control_weightage: p.control_weightage || "",
      control_design_score: p.control_design_score || "",
      control_effectiveness_score: p.control_effectiveness_score || "",
      control_risk_score: p.control_risk_score || "",
      control_risk_percentage: p.control_risk_percentage || "",
      control_risk_rating: p.control_risk_rating || "",
      residual_risk_score: p.residual_risk_score || "",
      residual_risk_rating: p.residual_risk_rating || "",
  
      control_effective_date: p.control_effective_date || "",
      control_nature: p.control_nature || "",
      control_type: p.control_type || "",
      frequency: p.frequency || "",
      control_owner: p.control_owner || "",
      applications_used: p.applications_used || "",
  
      walkthrough_evidences: "",
      population: "",
      sample_size: p.sample_size || "",
  
      /** ✅ ALL TEST PROCEDURES IN ONE CELL */
      steps_required: combinedSteps,
  
      tod: p.tod || "",
      tod_status: "-",
      toe: "-",
      toe_status: "-",
      audit_opinion: "_",
      da_performed: p.da_performed || "",
      da_scenario: p.da_scenario || "",
      additional_da_identification: p.additional_da_identification || [],
      source_of_da: p.source_of_da || "",
  
      _groupKey: `${p.process_name}|${p.subprocess_name}|${riskCounter}`
    });
  
    riskCounter++;
  });
  
  const getRowSpan = (rows, rowIndex, groupKey) => {
    if (rowIndex > 0 && rows[rowIndex - 1]._groupKey === groupKey) {
      return 0;
    }
  
    let span = 1;
    for (let i = rowIndex + 1; i < rows.length; i++) {
      if (rows[i]._groupKey === groupKey) span++;
      else break;
    }
    return span;
  };
  
  const SECTIONS = {
    "": {
      title: "",
      bg: "#FFFFFF",
      color: "#000000"
    },
    "INHERENT RISK SCORE": {
      title: "INHERENT RISK SCORE",
      bg: "#FFFFFF",
      color: "#000000"
    },
    "RISKS": {
      title: "Risks",
      // bg: "#FF0000",
      bg: "#FFFFFF",
    color: "#000000"
    },
    "FINANCIAL STATEMENT ASSERTIONS": {
      title: "Financial Statement Assertions",
      // bg: "#FFFF00",
      bg: "#FFFFFF",
   color: "#000000"
    },
    "CONTROL SCORE": {
      title: "CONTROL SCORE",
      bg: "#FFFFFF",
      color: "#000000"
    },
    "CONTROL ATTRIBUTES": {
      title: "CONTROL ATTRIBUTES",
      bg: "#FFFFFF",
      color: "#000000"
    },
    "TESTING ATTRIBUTES": {
      title: "Testing Attributes",
      bg: "#FFFFFF",
      color: "#000000"
    },
    "TEST OF DESIGN": {
      title: "Testing of Design",
      bg: "#FFFFFF",
      color: "#000000"
    },
    "TEST OF EFFECTIVENESS": {
      title: "Testing of Effectiveness",
      bg: "#FFFFFF",
      color: "#000000"
    }
  };
  

  const COLUMNS = [
    { key: "sr_no", section: "", header: "Sr No", sub: "", width: 100 },
    { key: "process_name", section: "", header: "Process", sub: "Process name", width: 175 },
    { key: "subprocess_name", section: "", header: "Sub process Name", sub: "Underlying sub-process name within each process", width: 156 },
    { key: "risk_no", section: "", header: "Risk #", sub: "Unique identification for the risk entity", width: 135 },
    { key: "risk_description", section: "INHERENT RISK SCORE", header: "Risk Description", sub: "Broad description of the process specific risks and corresponding impact", width: 242 },
    { key: "likelihood_of_occurrence_score", section: "INHERENT RISK SCORE", header: "Likelihood of occurrence \n(Frequency)\n\nAlmost Certain (5) / Likely (4) / Possible (3) / Unlikely (2)/ Rare (1)", sub: "Expected Likelihood of the risk event (As per scale)", width: 134 },
    { key: "impact_of_occurrence_score", section: "INHERENT RISK SCORE", header: "Impact of occurrence\n(Severity)\n\n\nExtreme (5) / Major (4) / Moderate (3) / Minor (2)/ Incidental (1)", sub: "Expected Severity of the risk event (As per scale)", width: 120 },
    { key: "inherent_risk_score", section: "INHERENT RISK SCORE", header: "Inherent risk score\n[Likelihood (F) * Impact (G)]", sub: "Score of risk as per its frequency and severity, without any checks in place", width: 118 },
    { key: "inherent_risk_rating", section: "INHERENT RISK SCORE", header: "Inherent Risk Rating - Inherent risk scores and rating: \n1 to 3: Low Risk; \n4 to 6: Medium Risk; \n7 to 10: High Risk;\n11 to 15: Very High Risk;\n16 to 25: Significant Risk", sub: "", width: 152 },
    { key: "financial_risk", section: "RISKS", header: "Financial Risk - Reporting", sub: "", width: 104 },
    { key: "regulatory_risk", section: "RISKS", header: "Regulatory Risk", sub: "", width: 104 },
    { key: "operational_risk", section: "RISKS", header: "Operational Risk", sub: "", width: 104 },
    { key: "fraud_risk", section: "RISKS", header: "Fraud Risk", sub: "", width: 104 },
    { key: "reputational_risk", section: "RISKS", header: "Reputational Risk", sub: "", width: 104 },
    { key: "process_description", section: "", header: "Process Description", sub: "Broad description of the process corresponding to risk", width: 478 },
    { key: "completeness", section: "FINANCIAL STATEMENT ASSERTIONS", header: "Completeness", sub: "", width: 104 },
    { key: "existence", section: "FINANCIAL STATEMENT ASSERTIONS", header: "Existence / Occurrence", sub: "", width: 104 },
    { key: "accuracy", section: "FINANCIAL STATEMENT ASSERTIONS", header: "Accuracy", sub: "", width: 104 },
    { key: "valuation", section: "FINANCIAL STATEMENT ASSERTIONS", header: "Valuation", sub: "", width: 104 },
    { key: "rights", section: "FINANCIAL STATEMENT ASSERTIONS", header: "Rights & Obligations", sub: "", width: 104 },
    { key: "disclosure", section: "FINANCIAL STATEMENT ASSERTIONS", header: "Disclosure", sub: "", width: 104 },
    { key: "control_number", section: "", header: "Control#", sub: "Unique identification for each control mapped to risks", width: 137 },
    { key: "control_description", section: "", header: "Control Description", sub: "Broad description of the risk specific controls and corresponding impact", width: 403 },
    { key: "control_weightage", section: "", header: "Control Weightage", sub: "Weight Assigned to controls basis inherent risk rating", width: 110 },
    { key: "control_design_score", section: "CONTROL SCORE", header: "Control Design (CD)", sub: "Assessment of design criticality of the control for risk mitigation (To be filled by Auditor)", width: 104 },
    { key: "control_effectiveness_score", section: "CONTROL SCORE", header: "Control Effectiveness (CE)", sub: "Assessment of effectiveness of the control in mitigating the risk (To be filled by Auditor)", width: 125 },
    { key: "control_risk_score", section: "CONTROL SCORE", header: "Control Risk Score", sub: "Cumulative effectiveness of control in risk mitigation", width: 110 },
    { key: "control_risk_percentage", section: "CONTROL SCORE", header: "Control Risk %", sub: "% of control score out of total score", width: 104 },
    { key: "control_risk_rating", section: "CONTROL SCORE", header: "Control Risk Rating", sub: "", width: 104 },
    { key: "residual_risk_score", section: "CONTROL SCORE", header: "Residual Risk Score\n\n(Inherent Risk Score * (1 - Control Impact%)", sub: "Risk score after implementation of controls across it", width: 125 },
    { key: "residual_risk_rating", section: "CONTROL SCORE", header: "Residual Risk Rating\n\n(1 to 3: Low; \n3.1 to 6: Medium; \n6.1 to 9: High;\n9.1 to 12: Very High;\n>12.1: Significant)", sub: "", width: 110 },
    { key: "control_effective_date", section: "CONTROL ATTRIBUTES", header: "Control Effective Date", sub: "", width: 104 },
    { key: "control_nature", section: "CONTROL ATTRIBUTES", header: "Nature of Control", sub: "Control applicable is preventive (pro-active) or detective in nature", width: 101 },
    { key: "control_type", section: "CONTROL ATTRIBUTES", header: "Type of Control", sub: "Applied control is manual or system based in nature", width: 153 },
    { key: "frequency", section: "CONTROL ATTRIBUTES", header: "Frequency", sub: "How frequently the control needs to be assessed by the assessor", width: 121 },
    { key: "control_owner", section: "CONTROL ATTRIBUTES", header: "Control Owner", sub: "", width: 104 },
    { key: "applications_used", section: "TESTING ATTRIBUTES", header: "Application Used", sub: "", width: 104 },
    { key: "walkthrough_evidences", section: "TESTING ATTRIBUTES", header: "Walkthrough Evidences / Demonstration Notes", sub: "(To be filled by Auditor)", width: 104 },
    { key: "population", section: "TESTING ATTRIBUTES", header: "Population", sub: "(To be filled by Auditor)", width: 104 },
    { key: "sample_size", section: "TESTING ATTRIBUTES", header: "Sample Size", sub: "(To be filled by Auditor)", width: 104 },
    { key: "steps_required", section: "TESTING ATTRIBUTES", header: "Test Procedure", sub: "Baseline test procedure are written", width: 584 },
    { key: "tod", section: "TEST OF DESIGN", header: "TOD (Pass or Fail)", sub: "(To be filled by Auditor)", width: 121 },
    { key: "tod_status", section: "TEST OF DESIGN", header: "TOD Status", sub: "(To be filled by Auditor)", width: 104 },
    { key: "toe", section: "TEST OF EFFECTIVENESS", header: "TOE (Pass or Fail)", sub: "(To be filled by Auditor)", width: 104 },
    { key: "toe_status", section: "TEST OF EFFECTIVENESS", header: "TOE Status", sub: "(To be filled by Auditor)", width: 104 },
    { key: "audit_opinion", section: "", header: "Audit Opinion/ Remarks", sub: "", width: 447 },
    { key: "da_performed", section: "", header: "Data Analytics Performed (Yes/No)", sub: "", width: 110 },
    { key: "da_scenario", section: "", header: "Data Analytics Objective", sub: "", width: 320 },
    { key: "additional_da_identification", section: "", header: "Data Analytics Steps", sub: "", width: 586 },
    { key: "source_of_da", section: "", header: "Source of Data Analytics Objective", sub: "", width: 123 },
  ];

  const gridColumns = COLUMNS.map((col) => ({
    field: col.key,
    headerName: col.header,
    width: col.width,
    sortable: false,
    renderCell: (params) => {
      const value = params.value;
  
      // Suppress duplicate values (simulate rowSpan)
      const rowIndex = params.api.getRowIndexRelativeToVisibleRows(params.id);
      const rows = filteredTableData;
      if (
        rowIndex > 0 &&
        rows[rowIndex]._groupKey === rows[rowIndex - 1]._groupKey &&
        !["steps_required", "tod", "tod_status", "toe", "toe_status"].includes(col.key)
      ) {
        return "";
      }
  
      return highlightMatch(value, searchText);
    }
  }));
  
const buildSectionRow = () => {
  const result = [];
  let currentSection = null;
  let span = 0;

  COLUMNS.forEach(col => {
    if (!col.section) {
      if (currentSection) {
        result.push({ section: currentSection, span });
        currentSection = null;
        span = 0;
      }
      result.push({ section: "", span: 1 });
      return;
    }

    if (col.section === currentSection) {
      span++;
    } else {
      if (currentSection) {
        result.push({ section: currentSection, span });
      }
      currentSection = col.section;
      span = 1;
    }
  });

  if (currentSection) {
    result.push({ section: currentSection, span });
  }

  return result;
};

  

  const escapeRegExp = (string) => {
    // Escape special regex characters to prevent ReDoS attacks
    return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  };

  const highlightMatch = (text, search) => {
    if (!search) return text;
    // Escape the search string to prevent ReDoS vulnerability
    const escapedSearch = escapeRegExp(search);
    const regex = new RegExp(`(${escapedSearch})`, "gi");
    return text
      ? text
          .toString()
          .split(regex)
          .map((part, i) =>
            part.toLowerCase() === search.toLowerCase() ? (
              <mark key={i} className="rcm-highlight">
                {part}
              </mark>
            ) : (
              part
            )
          )
      : "";
  };

  const filteredTableData = tableData.filter((row) =>
    Object.values(row).some((val) => {
      if (Array.isArray(val)) {
        return val.some((item) =>
          item.toString().toLowerCase().includes(searchText.toLowerCase())
        );
      }
      return val && val.toString().toLowerCase().includes(searchText.toLowerCase());
    })
  );

  const gridRows = filteredTableData.map((row, index) => ({
    id: index,
    ...row,
    sr_no: row.risk_no,
    control_number: `${row.risk_no} -`
  }));
  

  const SECTION_COLORS = { 
    // "INHERENT RISK SCORE": "#002060",
    // "RISKS": "red",
    // "FINANCIAL STATEMENT ASSERTIONS": "#FFFF00",
    // "CONTROL SCORE": "#002060",
    // "CONTROL ATTRIBUTES": "#002060",
    // "TESTING ATTRIBUTES": "#002060"
  };


  const handleExportExcel = () => {
    if (!tableData.length) return;

    try {
    const wb = XLSX.utils.book_new();
    const processName = tableData[0]?.process_name || " ";
    const excelTitle = title
  ? `Risk Control Matrix (RCM) : ${title}`
  : "Risk Control Matrix (RCM)";

    const aoa = [];

    // Add disclaimer as first row
    const disclaimerRow = ['Disclaimer: This content was generated using Gen AI. While we strive for accuracy, it may not reflect human expertise or opinions. We encourage readers to verify important information.'];
    for (let i = 1; i < 50; i++) disclaimerRow.push('');
    aoa.push(disclaimerRow);

    const titleRow = [`${excelTitle}`];
for (let i = 1; i < 50; i++) titleRow.push('');
aoa.push(titleRow);

    const emptyRow = [];
    for (let i = 0; i < 50; i++) emptyRow.push('');
    aoa.push(emptyRow);
    

const sectionRow = [];
let lastSection = null;
let sectionStartIdx = 0;

COLUMNS.forEach((col, idx) => {
  if (col.section !== lastSection) {
    if (lastSection !== null) {
      const sectionTitle = lastSection || '';
      for (let i = sectionStartIdx; i < idx; i++) {
        if (i === sectionStartIdx) {
          sectionRow.push(sectionTitle);
        } else {
          sectionRow.push('');
        }
      }
    }
    lastSection = col.section;
    sectionStartIdx = idx;
  }
});

const sectionTitle = lastSection || '';
for (let i = sectionStartIdx; i < COLUMNS.length; i++) {
  if (i === sectionStartIdx) {
    sectionRow.push(sectionTitle);
  } else {
    sectionRow.push('');
  }
}

aoa.push(sectionRow);
    
    aoa.push([
      'Sr No',
      'Process',
      'Sub process Name',
      'Risk #',
      'Risk Description',
      'Likelihood of occurrence \n(Frequency)\n\nAlmost Certain (5) / Likely (4) / Possible (3) / Unlikely (2)/ Rare (1)',
      'Impact of occurrence\n(Severity)\n\n\nExtreme (5) / Major (4) / Moderate (3) / Minor (2)/ Incidental (1)',
      'Inherent risk score\n[Likelihood (F) * Impact (G)]',
      'Inherent Risk Rating - Inherent risk scores and rating: \n1 to 3: Low Risk; \n4 to 6: Medium Risk; \n7 to 10: High Risk;\n11 to 15: Very High Risk;\n16 to 25: Significant Risk',
      'Financial Risk - Reporting',
      'Regulatory Risk',
      'Operational Risk',
      'Fraud Risk',
      'Reputational Risk',
      'Process Description',
      'Completeness',
      'Existence/Occurrence',
      'Accuracy',
      'Valuation',
      'Rights & Obligations',
      'Disclosure',
      'Control#',
      'Control Description',
      'Control \nWeightage ',
      'Control Design (CD)\n',
      'Control Effectiveness (CE)\n',
      'Control Risk Score\n',
      'Control Risk %',
      'Control Risk Rating',
      'Residual Risk Score\n\n(Inherent Risk Score * (1 - Control Impact%)',
      'Residual Risk Rating\n\n(1 to 3: Low; \n3.1 to 6: Medium; \n6.1 to 9: High;\n9.1 to 12: Very High;\n>12.1: Significant)',
      'Control \nEffective Date',
      'Nature of\n Control\n',
      'Type of\nControl\n',
      'Frequency ',
      'Control Owner',
      'Application Used',
      'Walkthrough Evidences / Demonstration Notes',
      'Population',
      'Sample Size',
      'Test Procedure',
      'TOD\n(Pass \nor \nFail)',
      'TOD Status  ',
      'TOE\n(Pass \nor \nFail)',
      'TOE Status  ',
       'Audit Opinion/ Remarks',
      'Data Analytics Performed (Yes/No)',
      'Data Analytics Objective',
      'Data Analytics Steps',
      'Source of Data Analytics Objective',
    ]);
    
    const subHeaderRow = [
      '',
      'Process name',
      'Underlying sub-process name within each process',
      'Unique identification for the risk entity',
      'Broad description of the process specific risks and corresponding impact',
      'Expected Likelihood of the risk event (As per scale)\n\n',
      'Expected Severity of the risk event (As per scale)\n\n',
      'Score of risk as per its frequency and severity, without any checks in place',
      '',
      '',
      '',
      '',
      '',
      '',
      'Broad description of the process corresponding to risk',
      '',
      '',
      '',
      '',
      '',
      '',
      'Unique identification for each control mapped to risks',
      'Broad description of the risk specific controls and corresponding impact',
      'Weight Assigned to controls\n basis inherent risk rating\n',
      'Assessment of design criticality of the control for risk mitigation (To be filled by Auditor)',
      'Assessment of effectiveness of the control in mitigating the risk (To be filled by Auditor)',
      'Cumulative effectiveness of control in risk mitigation',
      '% of  control score out of total score',
      '',
      'Risk score after implementation of controls across it',
      '',
      '',
      'Control applicable is preventive (pro-active) or detective in nature',
      'Applied control is manual or system based in nature',
      'How frequently the control needs to be assessed by the assessor',
      '',
      '',
      '(To be filled by Auditor)',
      '(To be filled by Auditor)',
      '(To be filled by Auditor)',
      'Baseline test procedure are written',
      '(To be filled by Auditor)',
      '(To be filled by Auditor)',
      '(To be filled by Auditor)',
      '(To be filled by Auditor)',
      '',
      '',
      '',
      '',
      ''
    ];
    aoa.push(subHeaderRow);
    
    const riskGroups = {};
    let dataRowIndex = 0;
    
    tableData.forEach((row) => {
      const riskKey = `${row.process_name}|${row.subprocess_name}|${row.risk_no}`;

      if (!riskGroups[riskKey]) {
        riskGroups[riskKey] = {
          startRow: 6 + dataRowIndex,  // Updated from 5 to 6 (added disclaimer row)
          count: 0
        };
      }

      riskGroups[riskKey].count++;

      const likelihood = parseFloat(row.likelihood_of_occurrence_score) || 0;
      const impact = parseFloat(row.impact_of_occurrence_score) || 0;

      const riskType = (row.risk_type || '').toLowerCase();
      const financial = riskType.includes('financial') ? '✓' : '-';
      const regulatory = riskType.includes('regulatory') ? '✓' : '-';
      const operational = riskType.includes('operational') ? '✓' : '-';
      const fraud = riskType.includes('fraud') ? '✓' : '-';
      const reputational = riskType.includes('reputational') ? '✓' : '-';

      const assertions = Array.isArray(row.financial_statement_assertions) ? row.financial_statement_assertions : [];
      const completeness = assertions.some(a => a.toLowerCase().includes('completeness')) ? '✓' : '-';
      const existence = assertions.some(a => a.toLowerCase().includes('existence') || a.toLowerCase().includes('occurrence')) ? '✓' : '-';
      const accuracy = assertions.some(a => a.toLowerCase().includes('accuracy')) ? '✓' : '-';
      const valuation = assertions.some(a => a.toLowerCase().includes('valuation')) ? '✓' : '-';
      const rights = assertions.some(a => a.toLowerCase().includes('rights') || a.toLowerCase().includes('obligations')) ? '✓' : '-';
      const disclosure = assertions.some(a => a.toLowerCase().includes('disclosure')) ? '✓' : '-';

      const controlDesc = Array.isArray(row.control_description) ? row.control_description.join('\n') : (row.control_description || '');
      const daSteps = Array.isArray(row.additional_da_identification) ? row.additional_da_identification.join('\n') : (row.additional_da_identification || '');

      let testProcedure = '';
      if (row.steps_required) {
        const steps = row.steps_required.split('\n').filter(step => step.trim());
        if (steps.length > 0) {
          testProcedure = steps.map(step => '• ' + step.trim()).join('\n');
        }
      }

      const excelRow = 7 + dataRowIndex;  // Updated from 6 to 7 (added disclaimer row)
      
      aoa.push([
        row.risk_no,
        row.process_name || '', 
        row.subprocess_name || '', 
        row.risk_no || '', 
        row.risk_description || '',
        likelihood > 0 ? likelihood : '', 
        impact > 0 ? impact : '', 
        { f: `F${excelRow}*G${excelRow}` },
        { f: `IF(H${excelRow}<=3,"Low Risk",IF(H${excelRow}<=6,"Medium Risk",IF(H${excelRow}<=10,"High Risk",IF(H${excelRow}<=15,"Very High Risk",IF(H${excelRow}<=25,"Significant Risk","-")))))` },
        financial, regulatory, operational, fraud, reputational, 
        row.process_description || '',
        completeness, existence, accuracy, valuation, rights, disclosure,
        row.risk_no || '-', 
        controlDesc, 
        row.control_weightage || '', 
        row.control_design_score || '', 
        row.control_effectiveness_score || '',
        { f: `(Y${excelRow}*Z${excelRow})/X${excelRow}` },
        { f: `(AA${excelRow}*4)` }, 
        { f: `IF(AB${excelRow}<40,"Significant Improvement Needed",IF(AB${excelRow}<60,"Improvement Needed ",IF(AB${excelRow}<80,"Satisfactory",IF(AB${excelRow}<90,"Effective",IF(AB${excelRow}>=90,"Robust","-")))))` }, 
        { f: `H${excelRow}*(1-(AB${excelRow}/100))` }, 
        { f: `IF(AD${excelRow}<=3,"Low",IF(AD${excelRow}<=6,"Medium",IF(AD${excelRow}<=9,"High",IF(AD${excelRow}<=12,"Very High",IF(AD${excelRow}>12,"Significant","-")))))` }, 
        row.control_effective_date || '',
        row.control_nature || '', 
        row.control_type || '', 
        row.frequency || '', 
        row.control_owner || '',
        row.applications_used || '', 
        '', 
        '', 
        row.sample_size || '', 
        testProcedure, 
        row.tod || '', 
        '', 
        '', 
        '', 
          '',
        row.da_performed || '-', 
        row.da_scenario || '', 
        daSteps, 
        row.source_of_da || '',
      ]);
      
      dataRowIndex++;
    });
    
    const mergesToAdd = [];
    
    Object.values(riskGroups).forEach(group => {
      if (group.count > 1) {
        const endRow = group.startRow + group.count - 1;
        
        for (let col = 0; col <= 39; col++) {
          mergesToAdd.push({ s: { r: group.startRow, c: col }, e: { r: endRow, c: col } });
        }

        for (let col = 45; col <= 49; col++) {
          mergesToAdd.push({ s: { r: group.startRow, c: col }, e: { r: endRow, c: col } });
        }
        
      }
    });
    
    const ws = XLSX.utils.aoa_to_sheet(aoa);

    ws['!freeze'] = { xSplit: 0, ySplit: 6, topLeftCell: 'A7', activePane: 'bottomLeft' };  // Updated from ySplit: 5 to 6
    
    ws['!cols'] = COLUMNS.map(col => {
      return { wch: col.width / 7.5 };
    });
    
    const range = XLSX.utils.decode_range(ws['!ref']);
    
    for (let R = range.s.r; R <= range.e.r; R++) {
      for (let C = range.s.c; C <= range.e.c; C++) {
        const cellAddress = XLSX.utils.encode_cell({ r: R, c: C });
        const cell = ws[cellAddress];
        if (!cell) continue;
        
        if (R === 0) {
          // Disclaimer row styling
          cell.s = {
            font: { italic: true, sz: 9, color: { rgb: "#010101ff" } },
            alignment: { horizontal: "left", vertical: "center", wrapText: true }
          };
        }
        else if (R === 1) {
          // Title row styling
          cell.s = {
            font: { bold: true, sz: 12, color: { rgb: "000000" } },
            alignment: { horizontal: "left", vertical: "center" },
            fill: { fgColor: { rgb: "FFFFFF" } }
          };
        }
        else if (R === 3) {
          let sectionFillColor = 'FFFFFF';
          let sectionFontColor = '000000';
          
          const colSection = COLUMNS[C]?.section || '';
          
          if (colSection === 'INHERENT RISK SCORE') {
            sectionFillColor = 'BFBFBF';
          } 
          else if (colSection === 'RISKS') {
            // sectionFillColor = 'FF0000';
            // sectionFontColor = 'FFFFFF';
            sectionFillColor = 'BFBFBF';
          } 
          else if (colSection === 'FINANCIAL STATEMENT ASSERTIONS') {
            // sectionFillColor = 'FFFF00';
            sectionFillColor = 'BFBFBF';
          }
          else if (colSection === 'CONTROL SCORE') {
            sectionFillColor = 'BFBFBF';
          }
          else if (colSection === 'CONTROL ATTRIBUTES') {
            sectionFillColor = 'A5A5A5';
          }
          else if (colSection === 'TESTING ATTRIBUTES') {
            sectionFillColor = 'A5A5A5';
          }
          else if (colSection === 'TEST OF DESIGN') {
            sectionFillColor = 'A5A5A5';
          }
          else if (colSection === 'TEST OF EFFECTIVENESS') {
            sectionFillColor = 'A5A5A5';
          }
          
          cell.s = { 
            font: { bold: true, sz: 11, color: { rgb: sectionFontColor } }, 
            alignment: { horizontal: "center", vertical: "center" }, 
            fill: { fgColor: { rgb: sectionFillColor } } 
          };
        }
        else if (R === 4) {
          // Header row styling
          const colSection = COLUMNS[C]?.section || '';
          let fillColor = '002060';

          if (colSection === 'RISKS') {
            // fillColor = 'FF0000';
            fillColor = '002060';
          } else if (colSection === 'FINANCIAL STATEMENT ASSERTIONS') {
            // fillColor = 'FFFF00';
            fillColor = '002060';
          }

          cell.s = {
            font: { bold: true, sz: 8, color: { rgb: fillColor === 'FFFF00' ? "000000" : "FFFFFF" } },
            alignment: { horizontal: "center", vertical: "center", wrapText: true },
            fill: { fgColor: { rgb: fillColor } },
            border: {
              top: { style: "thin", color: { rgb: "000000" } },
              bottom: { style: "thin", color: { rgb: "000000" } },
              left: { style: "thin", color: { rgb: "000000" } },
              right: { style: "thin", color: { rgb: "000000" } }
            }
          };
        }
        else if (R === 5) {
          // Sub-header row styling
          cell.s = {
            font: { italic: true, sz: 8, color: { rgb: "000000" } },
            alignment: { horizontal: "left", vertical: "center", wrapText: true, shrinkToFit: false },
            fill: { fgColor: { rgb: "FFFFFF" } },
            border: {
              top: { style: "thin", color: { rgb: "000000" } },
              bottom: { style: "thin", color: { rgb: "000000" } },
              left: { style: "thin", color: { rgb: "000000" } },
              right: { style: "thin", color: { rgb: "000000" } }
            }
          };
        }
        else if (R >= 6) {

          const centerColKeys = [
            'sr_no', 'risk_no', 'likelihood_of_occurrence_score', 'impact_of_occurrence_score',
            'inherent_risk_score', 'inherent_risk_rating', 'financial_risk', 'regulatory_risk',
            'operational_risk', 'fraud_risk', 'reputational_risk', 'completeness',
            'existence', 'accuracy', 'valuation', 'rights', 'disclosure', 'control_number',
            'control_weightage', 'control_design_score', 'control_effectiveness_score',
            'control_risk_score', 'control_risk_percentage', 'control_risk_rating',
            'residual_risk_score', 'residual_risk_rating', 'control_effective_date',
            'tod', 'tod_status', 'toe', 'toe_status', 'da_performed'
          ];
          
          const shouldCenter = centerColKeys.includes(COLUMNS[C]?.key);
          
          cell.s = {
            font: { sz: 9, color: { rgb: "000000" } },
            alignment: {
              horizontal: shouldCenter ? "center" : "left",
              vertical: "top",
              wrapText: true
            },
            fill: { fgColor: { rgb: "FFFFFF" } },
            border: {
              top: { style: "thin", color: { rgb: "000000" } },
              bottom: { style: "thin", color: { rgb: "000000" } },
              left: { style: "thin", color: { rgb: "000000" } },
              right: { style: "thin", color: { rgb: "000000" } }
            }
          };
        }
      }
    }
    
const sectionMerges = [];
let currentSection = null;
let sectionStart = 0;

COLUMNS.forEach((col, idx) => {
  if (col.section !== currentSection) {
    if (currentSection !== null && sectionStart < idx - 1) {
      sectionMerges.push({ s: { r: 3, c: sectionStart }, e: { r: 3, c: idx - 1 } });  // Updated from r: 2 to r: 3
    }
    currentSection = col.section;
    sectionStart = idx;
  }
});

if (sectionStart < COLUMNS.length - 1) {
  sectionMerges.push({ s: { r: 3, c: sectionStart }, e: { r: 3, c: COLUMNS.length - 1 } });  // Updated from r: 2 to r: 3
}

ws['!merges'] = [
  { s: { r: 0, c: 0 }, e: { r: 0, c: COLUMNS.length - 1 } },  // Disclaimer row merge
  { s: { r: 1, c: 0 }, e: { r: 1, c: COLUMNS.length - 1 } },  // Title row merge (updated from r: 0 to r: 1)
  ...sectionMerges,
  ...mergesToAdd
];
    
    ws['!rows'] = [
      { hpt: 30 },    // Disclaimer row height
      { hpt: 25 },    // Title row height
      { hpt: 12 },    // Empty row height
      { hpt: 18 },    // Section row height
      { hpt: 217.5 }, // Header row height
      { hpt: 80 }     // Sub-header row height
    ];
    
    XLSX.utils.book_append_sheet(wb, ws, "RCM Analysis");
    const safeTitle = (title || "RCM_Analysis").replace(/[^a-z0-9]/gi, "_");
    const workbookBuffer = XLSX.write(wb, { bookType: "xlsx", type: "array" });
    const blob = new Blob([workbookBuffer], {
      type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${safeTitle}.xlsx`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error("Failed to export RCM Excel", error);
    }
    
  };
  
 
  
  return (
    <div className="rcm-container">
      {title && <h2 className="rcm-title">{title}</h2>}

      <div className="rcm-toolbar">
        <input
          type="text"
          placeholder="Search in table..."
          value={searchText}
          onChange={e => setSearchText(e.target.value)}
          className="rcm-search-input"
        />
        <button onClick={handleExportExcel} className="rcm-export-button">
          <span role="img" aria-label="excel" className="rcm-export-icon">
            📊
          </span>
          Export 
        </button>
      </div>

      <div style={{ height: "80vh", width: "100%" }}>
  <DataGrid
    rows={gridRows}
    columns={gridColumns}
    disableColumnMenu
    disableRowSelectionOnClick
    density="compact"
    getRowHeight={() => "auto"}
    sx={{
      "& .MuiDataGrid-cell": {
        whiteSpace: "normal",
        lineHeight: "1.4",
         alignItems: "center",
    display: "flex"
      },
      "& .MuiDataGrid-cell[data-field='steps_required']": {
        justifyContent: "center",
        textAlign: "center"
      }
    }}
    // experimentalFeatures={{ columnGrouping: true }}
    // columnGroupingModel={columnGroupingModel}
  />
</div>

   
      <div className="application-chat-response-disclaimer">
        <span>This content was generated using Gen AI. While we strive for accuracy,
           it may not reflect human expertise or opinions. 
           We encourage readers to verify important information.
        </span>
      </div>
    </div>
  );
};

export default RcmTablePage;
