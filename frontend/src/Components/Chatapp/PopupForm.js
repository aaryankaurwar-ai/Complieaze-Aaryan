import React, { useState, useEffect, useRef } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faTimes, faInfoCircle } from "@fortawesome/free-solid-svg-icons";
import { RxCross2 } from "react-icons/rx";
import DatePicker from "react-datepicker";
import "react-datepicker/dist/react-datepicker.css";
import Select from "react-select";
import "./PopupForm.css";
import axios from "axios";
import MultiSelectDropdown from "../Admin/Multiselectdropdown";
import { toast } from "react-toastify";
import { SlCalender } from "react-icons/sl";
import "react-toastify/dist/ReactToastify.css";
import config from "../../config";

const PopupForm = ({ isOpen, onClose, onSubmit, currentActiveRegulator }) => {
  const [subject, setSubject] = useState("");
  const [date, setDate] = useState(null);
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const [documentType, setDocumentType] = useState("");
  const [sheetname, setSheetnames] = useState([]);
  const [selectedSheetName, setSelectedSheetName] = useState("");
  const [tooltipVisible, setTooltipVisible] = useState(false);
  const [headertooltipVisible, setHeaderTooltipVisible] = useState(false);
  const [sheetnametooltipVisible, setSheetnameTooltipVisible] = useState(false);
  const [columntooltipVisible, setColumnTooltipVisible] = useState(false);
  const [rcmType, setRcmType] = useState("");
  const [processNoteTitle, setProcessNoteTitle] = useState("");

  const [errors, setErrors] = useState({
    subject: false,
    file: false,
    documentType: false,
    regulator: false, 
    processNoteTitle: false,
  });
  const [fileSizeError, setFileSizeError] = useState(false);
  const [tooltipDateVisible, setTooltipDateVisible] = useState(false);
  const [tooltipTypeVisible, setTooltipTypeVisible] = useState(false);
  const [tooltipFileVisible, setTooltipFileVisible] = useState(false);
  const [tooltipRegulatorVisible, setTooltipRegulatorVisible] = useState(false);
  const [regulators, setRegulators] = useState([]);
  // const [selectedRegulator, setSelectedRegulator] = useState("");
  const [selectedRegulator, setSelectedRegulator] = useState(currentActiveRegulator);
  const [selectedHeader, setSelectedHeader] = useState("");
  const [columns, setColumns] = useState([]);
  const [selectedColumns, setSelectedColumns] = useState([]);
  const [excelFile, setExcelFile] = useState(null);
  const [isUploadDisabled, setIsUploadDisabled] = useState(true);
  const [fileType, setFileType] = useState(null);
  const [isLoading, setLoading] = useState(false);
  // const [processDocType, setProcessDocType] = useState("");
  const [processDocType, setProcessDocType] = useState([]);

  const fileInputRef = useRef(null);
  const MAX_FILES = 5;

  useEffect(() => {
    const fetchRegulators = async () => {
      try {
        const response = await axios.get(config.PERMITTED_REGULATOR);
        setRegulators(response.data.regulators);
      } catch (error) {
        console.error("Error fetching regulators", error);
      }
    };

    fetchRegulators();
  }, []);

  // useEffect(() => {
  //   const filtered = processDocType.includes("rcm")
  //     ? regulators.filter(
  //         (reg) => reg === "SOP to RCM" || reg === "Internal Guidelines"
  //       )
  //     : regulators;

  //   if (filtered.length === 1 && !selectedRegulator) {
  //     setSelectedRegulator(filtered[0]);
  //   }
  // }, [regulators, processDocType, selectedRegulator]);

  const isRCMType = processDocType.includes("rcm");

  const handleRcmTypeChange = (type) => {
    setRcmType(type);
  };
  

  const isAuditorSelected = processDocType.includes("auditor_checklist");
  const isRCMSelected = processDocType.includes("rcm");

  // Auditor allows ONLY single file
  const isMultipleAllowed = isRCMSelected && !isAuditorSelected;

  // Disable Auditor checkbox if multiple files already uploaded
  const disableAuditorChecklist = isRCMSelected && uploadedFiles.length > 1;

  const handleFileUpload = async (event) => {
    const files = Array.from(event.target.files);

    if (files.length === 0) return;

    // ✅ Auditor Checklist allows ONLY one file
    if (isAuditorSelected && uploadedFiles.length >= 1) {
      toast.warning("Auditor Checklist allows only one document.");
      return;
    }

    if (uploadedFiles.length + files.length > MAX_FILES) {
      toast.error(`You can only upload up to ${MAX_FILES} files`);
      return;
    }

    setLoading(true);

    try {
      const processedFiles = [];

      for (const file of files) {
        const formData = new FormData();
        formData.append("file", file);

        const response = await fetch(config.UPLOAD_FILE_TYPE, {
          method: "POST",
          body: formData,
          credentials: "include",
        });

        if (response.status === 401) {
          setLoading(false);
          const errorResponse = await response.json();

          if (
            window.confirm(
              "Session expired. Please log in again. Click OK to log out."
            )
          ) {
            const authTypeResponse = await fetch(config.LOGOUT_API, {
              method: "POST",
              credentials: "include",
            });

            if (!authTypeResponse.ok) {
              throw new Error("Failed to get authentication type");
            }

            const authTypeData = await authTypeResponse.json();
            const authType = authTypeData.authentication_type;

            let logoutUrl;
            if (authType === "Microsoft") {
              logoutUrl = "/microsoft/logout";
            } else if (authType === "Google") {
              logoutUrl = "/google/logout";
            } else {
              throw new Error("Unknown authentication type");
            }

            const logoutResponse = await fetch(logoutUrl, {
              method: "GET",
              credentials: "include",
            });

            if (logoutResponse.ok) {
              window.location.href = "/";
            } else {
              console.error("Logout failed:", logoutResponse);
            }
          }
          return;
        }

        const data = await response.json();
        const fileSizeInMB = file.size / (1024 * 1024);

        if (fileSizeInMB > 5) {
          toast.error(`File ${file.name} exceeds 5MB size limit`);
          continue;
        }

        if (data.file_type === "pdf" || data.file_type === "word") {
          processedFiles.push({
            file: file,
            type: data.file_type,
            name: file.name,
          });
        } else if (data.file_type === "excel") {
          const sheetFormData = new FormData();
          sheetFormData.append("file", file);

          const sheetResponse = await axios.post(
            config.GET_EXCEL_SHEETNAME,
            sheetFormData,
            {
              headers: { "Content-Type": "multipart/form-data" },
              withCredentials: true,
            }
          );

          processedFiles.push({
            file: file,
            type: data.file_type,
            name: file.name,
            sheetNames: sheetResponse.data.sheet_names,
          });

          if (!excelFile) {
            setExcelFile(file);
            setSheetnames(sheetResponse.data.sheet_names);
          }
        }
      }

      setUploadedFiles((prev) => [...prev, ...processedFiles]);
      setErrors({ ...errors, file: false });

      if (uploadedFiles.length === 0 && processedFiles.length > 0) {
        setFileType(processedFiles[0].type);
      }

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    } catch (error) {
      console.error("Error uploading file:", error);
      toast.error("Error processing files. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleRemoveFile = (index) => {
    const updatedFiles = uploadedFiles.filter((_, i) => i !== index);
    setUploadedFiles(updatedFiles);

    if (updatedFiles.length === 0) {
      setFileType(null);
    }
  };

  const handleSheetNameChange = (selectedOption) => {
    setSelectedSheetName(selectedOption.value);
  };

  const handleHeaderChange = (e) => {
    setLoading(true);
    const newHeader = e.target.value;
    setSelectedHeader(newHeader);

    if (selectedSheetName && excelFile) {
      const formData = new FormData();
      formData.append("file", excelFile);
      formData.append("header", newHeader);
      formData.append("sheet_name", selectedSheetName);

      axios
        .post(config.GET_EXCEL_SHEETNAME_COLUMNS, formData)
        .then((response) => {
          const columns = response.data.columns;
          setColumns(columns);
          setIsUploadDisabled(false);
        })
        .catch((error) => {
          console.error("Error fetching columns:", error);
          toast.error(
            error.response?.data?.error ||
              "Failed to fetch columns. Please try again."
          );
          setIsUploadDisabled(true);
        })
        .finally(() => {
          setLoading(false);
        });
    } else {
      setLoading(false);
    }
  };

  const handleColumnChange = (selectedOptions) => {
    setSelectedColumns(selectedOptions);
  };

  const handleDateChange = (selectedDate) => {
    setDate(selectedDate);
  };

  const handleClose = () => {
    resetFormState();
    onClose();
  };

  const resetFormState = () => {
    // Clear file input DOM value
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }

    // Core fields
    setSubject("");
    setDate(null);
    setUploadedFiles([]);
    setFileType(null);

    // Output types
    setProcessDocType([]);

    // Regulator / dropdowns
    setSelectedRegulator("");
    setDocumentType("");

    // Excel-related
    setExcelFile(null);
    setSheetnames([]);
    setSelectedSheetName("");
    setSelectedHeader("");
    setColumns([]);
    setSelectedColumns([]);

    // UI + validation
    setErrors({ subject: false, file: false, documentType: false });
    setFileSizeError(false);
    setIsUploadDisabled(true);

    // Tooltips
    setTooltipVisible(false);
    setHeaderTooltipVisible(false);
    setSheetnameTooltipVisible(false);
    setColumnTooltipVisible(false);
    setTooltipDateVisible(false);
    setTooltipTypeVisible(false);
    setTooltipFileVisible(false);
    setTooltipRegulatorVisible(false);

    // setLoading(false);
  };

  const handleProcessDocTypeChange = (value) => {
    setProcessDocType((prev) => {
      let updated;

      // Block Auditor Checklist if multiple files already uploaded with RCM
      if (
        value === "auditor_checklist" &&
        prev.includes("rcm") &&
        uploadedFiles.length > 1
      ) {
        toast.warning(
          "Auditor Checklist allows only one document. Please remove extra files first."
        );
        return prev;
      }

      // Toggle logic (same as before)
      if (prev.includes(value)) {
        updated = prev.filter((v) => v !== value);
      } else {
        updated = [...prev, value];
      }

      // 🔁 Detect RCM enable / disable (existing behavior)
      const rcmChanged = prev.includes("rcm") !== updated.includes("rcm");

      if (rcmChanged && uploadedFiles.length > 0) {
        setUploadedFiles([]);
        setFileType(null);
        setExcelFile(null);
        setSheetnames([]);
        setSelectedSheetName("");
        setSelectedHeader("");
        setColumns([]);
        setSelectedColumns([]);

        if (fileInputRef.current) {
          fileInputRef.current.value = "";
        }

        toast.info("File selection cleared due to output type change.");
      }

      // ✅ If Auditor Checklist is newly selected → enforce single file
      if (
        !prev.includes("auditor_checklist") &&
        updated.includes("auditor_checklist") &&
        uploadedFiles.length > 1
      ) {
        setUploadedFiles((files) => files.slice(0, 1));
        toast.info("Only one file retained for Auditor Checklist.");
      }

      return updated;
    });
  };

  const handleSubmit = (event) => {
    event.preventDefault();

    const newErrors = {
      subject:
        (fileType === "pdf" || fileType === "word") && subject.trim() === "",
      file: uploadedFiles.length === 0,
      regulator:
        (fileType === "pdf" || fileType === "word") && selectedRegulator === "",
      sheetName: fileType === "excel" && selectedSheetName === "",
      columns:
        fileType === "excel" &&
        documentType === "RCM" &&
        selectedColumns.length === 0,
      header: fileType === "excel" && selectedHeader === "",
      processDocType: processDocType.length === 0,
      processNoteTitle: processDocType.includes("rcm_for_transcript") && processNoteTitle.trim() === "",
    };

    setErrors(newErrors);

    if (Object.values(newErrors).some((error) => error) || fileSizeError) {
      return;
    }

    const formattedDate = date
      ? `${String(date.getDate()).padStart(2, "0")}-${String(
          date.getMonth() + 1
        ).padStart(2, "0")}-${date.getFullYear()}`
      : "";

    const formData = new FormData();

    uploadedFiles.forEach((fileObj, index) => {
      formData.append(`files`, fileObj.file);
    });

    formData.append("subject", subject);
    formData.append("fileCount", uploadedFiles.length);

    if (fileType === "pdf" || fileType === "word") {
      formData.append("date", formattedDate);
      formData.append("regulator", selectedRegulator);
      const processDocTypeString = processDocType.join(",");
      formData.append("process_doc_type", processDocTypeString);
      if (processDocType.includes("rcm_for_transcript")) {
        formData.append("process_note_title", processNoteTitle);
      }
    } else if (fileType === "excel") {
      const fileInfo = {
        sheet_name: selectedSheetName,
        column_list: documentType === "RCM" ? selectedColumns : columns,
        header: selectedHeader,
        excel_type: documentType,
      };
      formData.append("file_info", JSON.stringify(fileInfo));
    }

    onSubmit(formData, processDocType);

    setSubject("");
    setProcessNoteTitle("");
    setDate(null);
    setUploadedFiles([]);
    setSelectedRegulator("");
    setSheetnames([]);
    setSelectedSheetName("");
    setSelectedColumns([]);
    setSelectedHeader("");
    setFileType(null);
    setProcessDocType([]);
    onClose();
  };
  

  const validateForm = () => {
    if (
      !fileType ||
      uploadedFiles.length === 0 ||
      processDocType.length === 0
    ) {
      return false;
    }
  
    if (fileType === "pdf" || fileType === "word") {
      // Ensure both subject and regulator are filled
      const isSubjectValid = subject.trim() !== "";
      const isRegulatorValid = selectedRegulator !== "" && selectedRegulator != null;
      const isProcessNoteTitleValid = !processDocType.includes("rcm_for_transcript") || processNoteTitle.trim() !== ""; 
      return isSubjectValid && isRegulatorValid;
    }
  
    if (fileType === "excel") {
      const isSubjectValid = subject.trim() !== "";
      const isSheetNameValid = selectedSheetName !== "";
      const isHeaderValid = selectedHeader !== "";
      
      if (documentType === "RCM") {
        const areColumnsValid = selectedColumns.length > 0;
        return (
          documentType !== "" &&
          isSubjectValid &&
          isSheetNameValid &&
          isHeaderValid &&
          areColumnsValid
        );
      } else {
        return (
          documentType !== "" &&
          isSubjectValid &&
          isSheetNameValid &&
          isHeaderValid
        );
      }
    }
  
    return false;
  };
  useEffect(() => {
    setIsUploadDisabled(!validateForm());
  }, [
    fileType,
    subject,
    selectedRegulator,
    documentType,
    selectedSheetName,
    selectedHeader,
    selectedColumns,
    uploadedFiles,
    processDocType,
  ]);

  if (!isOpen) return null;

  const handleRegulatorChange = (selectedOption) => {
    setSelectedRegulator(selectedOption?.value || "");
  };


  const filteredRegulators = processDocType.includes("rcm")
    ? regulators.filter(
        (reg) => reg === "SOP to RCM" || reg === "Internal Guidelines"
      )
    : regulators;

  // const regulatorOptions = filteredRegulators.map((reg) => ({
  //   value: reg,
  //   label: reg,
  // }));

  const regulatorOptions = regulators.map((reg) => ({
    value: reg,
    label: reg,
  }));

  const options = [
    { value: "auditor_checklist", label: "Auditor Checklist" },
    { value: "rcm", label: "RCM" },
  ];

  const customStyles = {
    container: (base) => ({
      ...base,
      width: "60%",
    }),
    control: (base) => ({
      ...base,
      minHeight: "38px",
    }),
    menuPortal: (base) => ({
      ...base,
      zIndex: 9999,
    }),
  };

  return (
    <div className="upload-popup-modal-overlay">
      <div className="upload-popup-modal-content">
        <div className="upload-popup-form-header">Upload Document</div>
        <FontAwesomeIcon
          icon={faTimes}
          onClick={handleClose}
          className="upload-popup-close-icon"
        />

        <hr className="upload-popup-hr" />

        <form className="upload-popup-form" onSubmit={handleSubmit}>
          <div className="upload-popup-form-group">
            <label style={{ position: "relative", display: "inline-block" }}>
              Output Type<span className="required-asterisk">*</span>
              <FontAwesomeIcon
                icon={faInfoCircle}
                className="upload-popup-info-icon"
                onMouseEnter={() => setTooltipTypeVisible(true)}
                onMouseLeave={() => setTooltipTypeVisible(false)}
              />
              {tooltipTypeVisible && (
                <div className="upload-type-tooltip">
                  Select one or both output types.
                  <br />
                  RCM allows multiple SOP uploads.
                </div>
              )}
            </label>

            <div className="upload-popup-checkbox-group">
              <label className="upload-popup-checkbox-item">
                <input
                  type="checkbox"
                  checked={processDocType.includes("auditor_checklist")}
                  disabled={disableAuditorChecklist}
                  onChange={() =>
                    handleProcessDocTypeChange("auditor_checklist")
                  }
                />
                <span>Auditor Checklist</span>
              </label>

              <label className="upload-popup-checkbox-item">
                <input
                  type="checkbox"
                  checked={processDocType.includes("rcm")}
                  onChange={() => handleProcessDocTypeChange("rcm")}
                />
                <span>RCM for SOP</span>
              </label>

              <label className="upload-popup-checkbox-item">
                <input
                  type="checkbox"
                  checked={processDocType.includes("rcm_for_transcript")}
                  onChange={() => handleProcessDocTypeChange("rcm_for_transcript")}
                />
                <span>RCM for Transcript</span>
              </label>
              
            </div>

            {errors.processDocType && (
              <span className="error-text">Please select an output type.</span>
            )}
          </div>

          {/* Upload Files - Only show if process doc type is selected */}
          {processDocType.length > 0 && (
  <div className="upload-popup-form-group">
    <label style={{ position: "relative", display: "inline-block" }}>
      Upload Document{isMultipleAllowed ? `s (Max ${MAX_FILES})` : ""}
      <span className="required-asterisk">*</span>
      <FontAwesomeIcon
        icon={faInfoCircle}
        onMouseEnter={() => setTooltipFileVisible(true)}
        onMouseLeave={() => setTooltipFileVisible(false)}
        className="upload-popup-info-icon"
      />
      {tooltipFileVisible && (
        <div className="upload-file-tooltip">
          {isMultipleAllowed
            ? `Select up to ${MAX_FILES} files (.pdf, .doc, .docx )`
            : "Select a file (.pdf, .xls, .doc, .docx or .xlsx)"}
        </div>
      )}
    </label>

    {/* Container for both button and file display */}
    <div style={{ display: "flex", flexDirection: "column", gap: "10px",width:"58%" }}>
      {/* Upload Button for RCM (multiple files) */}
      {isMultipleAllowed && (
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          disabled={uploadedFiles.length >= MAX_FILES}
          className="upload-docs-button"
          style={{
            backgroundColor: uploadedFiles.length >= MAX_FILES ? "#ccc" : "#3f9ba1",
            color: "white",
            padding: "8px 16px",
            border: "none",
            borderRadius: "4px",
            cursor: uploadedFiles.length >= MAX_FILES ? "not-allowed" : "pointer",
            fontSize: "14px",
            width: "45%",
          }}
          title={uploadedFiles.length >= MAX_FILES ? `Maximum ${MAX_FILES} documents can be uploaded` : ""}
        >
          Upload ({uploadedFiles.length}/{MAX_FILES})
        </button>
      )}

      <input
        ref={fileInputRef}
        type="file"
        accept=".pdf,.xls,.xlsx,.doc,.docx"
        onChange={handleFileUpload}
        className={`input-field ${errors.file ? "input-error" : ""}`}
        multiple={isMultipleAllowed}
        disabled={!isMultipleAllowed && uploadedFiles.length >= 1}
        style={{ display: "none" }}
      />

      {/* File display area */}
      <div
        onClick={() => {
          if (isMultipleAllowed && uploadedFiles.length >= MAX_FILES) return;
          if (!isMultipleAllowed && uploadedFiles.length >= 1) return;
          if (!isMultipleAllowed) fileInputRef.current?.click();
        }}
        className={`custom-file-upload ${errors.file ? "input-error" : ""}`}
        style={{
          cursor: isMultipleAllowed ? "default" : (uploadedFiles.length >= 1 ? "not-allowed" : "pointer")
        }}
      >
        {uploadedFiles.length === 0 ? (
          <div style={{ color: "#999", fontSize: "14px" }}>
            {isMultipleAllowed ? "Selected files will appear here..." : "Upload file..."}
          </div>
        ) : (
          <>
            {uploadedFiles.map((fileObj, index) => (
              <div
                className="upload-popup-uploaded-file-item"
                key={index}
                onClick={(e) => e.stopPropagation()}
              >
                <span className="uploaded-file-name" title={fileObj.name}>
                  {fileObj.name} ({fileObj.type})
                </span>
                <FontAwesomeIcon
                  icon={faTimes}
                  className="uploaded-file-remove"
                  onClick={(e) => {
                    e.stopPropagation();
                    handleRemoveFile(index);
                  }}
                />
              </div>
            ))}
          </>
        )}
      </div>
    </div>

    {errors.file && (
      <span className="error-text">At least one file is required.</span>
    )}
    {isLoading && (
      <div className="popupform-small-loader">
        <div className="popupform-loader-circle"></div>
      </div>
    )}
  </div>
)}

          {(fileType === "pdf" || fileType === "word") && (
            <>
              <div className="upload-popup-form-group">
                <label
                  style={{ position: "relative", display: "inline-block" }}
                >
               {processDocType.includes("rcm_for_transcript") ? "RCM Title" : (isRCMType ? "Title" : "Subject")}
                  <span className="required-asterisk">*</span>
                  <FontAwesomeIcon
                    icon={faInfoCircle}
                    onMouseEnter={() => setTooltipVisible(true)}
                    onMouseLeave={() => setTooltipVisible(false)}
                    className="upload-popup-info-icon"
                  />
                  {tooltipVisible && (
                    <div className="upload-subject-tooltip">
                      Unique subject name for retrieving the document later
                    </div>
                  )}
                </label>
                <input
                  type="text"
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  className={`input-field ${
                    errors.subject ? "input-error" : ""
                  }`}
                  required
                />
                {errors.subject && (
                  <span className="error-text">Subject is required.</span>
                )}
              </div>

              {/* Add this block right after the Subject field closes */}
            {processDocType.includes("rcm_for_transcript") && (
              <div className="upload-popup-form-group">
                <label style={{ position: "relative", display: "inline-block" }}>
                  Process Note Title<span className="required-asterisk">*</span>
                  <FontAwesomeIcon
                    icon={faInfoCircle}
                    onMouseEnter={() => setTooltipVisible(true)}
                    onMouseLeave={() => setTooltipVisible(false)}
                    className="upload-popup-info-icon"
                  />
                  {tooltipVisible && (
                    <div className="upload-subject-tooltip">
                      Enter the process note title
                    </div>
                  )}
                </label>
                <input
                  type="text"
                  value={processNoteTitle}
                  onChange={(e) => setProcessNoteTitle(e.target.value)}
                  className={`input-field ${errors.processNoteTitle ? "input-error" : ""}`}
                  required
                />
                {errors.processNoteTitle && (
                  <span className="error-text">Process Note Title is required.</span>
                )}
              </div>
            )}

              <div className="upload-popup-form-group">
                <label
                  className="regulator-label"
                  style={{ position: "relative", display: "inline-block" }}
                >
                  Select Repository<span className="required-asterisk">*</span>
                  <FontAwesomeIcon
                    icon={faInfoCircle}
                    className="upload-popup-info-icon"
                    onMouseEnter={() => setTooltipRegulatorVisible(true)}
                    onMouseLeave={() => setTooltipRegulatorVisible(false)}
                  />
                  {tooltipRegulatorVisible && (
                    <div className="upload-regulator-tooltip">
                      Please select the appropriate regulator for uploading the
                      document.
                    </div>
                  )}
                </label>
                <Select
                  options={regulatorOptions}
                  value={regulatorOptions.find(
                    (opt) => opt.value === selectedRegulator
                  )}
                  onChange={handleRegulatorChange}
                  placeholder="-- Select Internal Guidelines --"
                  menuPortalTarget={document.body}
                  styles={{
                    ...customStyles,
                    control: (base) => ({
                      ...base,
                      borderColor: errors.regulator ? "red" : base.borderColor,
                    }),
                  }}
                />
                {errors.regulator && (
                  <span className="error-text">Regulator is required.</span>
                )}
              </div>

              {(fileType === "pdf" || fileType === "word") && !isRCMType && (
                <div className="upload-popup-form-group">
                  <label className="upload-popup-date-label">
                    Date of Circular
                  </label>
                  <div className="datepicker-wrapper with-icon">
                    <DatePicker
                      selected={date}
                      onChange={handleDateChange}
                      dateFormat="dd-MM-yyyy"
                      placeholderText="Select Date"
                      className="input-field datepicker-input"
                      filterDate={(date) => date <= new Date()}
                    />
                    {/* Calendar icon inside input */}
                    <SlCalender className="datepicker-icon" />
                  </div>
                </div>
              )}
            </>
          )}

          {fileType === "excel" && sheetname.length > 0 && (
            <>
              <div className="upload-popup-form-group">
                <label
                  style={{ position: "relative", display: "inline-block" }}
                >
                  Subject<span className="required-asterisk">*</span>
                  <FontAwesomeIcon
                    icon={faInfoCircle}
                    onMouseEnter={() => setTooltipVisible(true)}
                    onMouseLeave={() => setTooltipVisible(false)}
                    className="upload-popup-info-icon"
                  />
                  {tooltipVisible && (
                    <div className="upload-subject-tooltip">
                      Unique subject name for retrieving the document later
                    </div>
                  )}
                </label>
                <input
                  type="text"
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  className={`input-field ${
                    errors.subject ? "input-error" : ""
                  }`}
                  required
                />
                {errors.subject && (
                  <span className="error-text">Subject is required.</span>
                )}
              </div>

              <div className="upload-popup-form-group">
                <label
                  style={{ position: "relative", display: "inline-block" }}
                >
                  Select Sheet Name<span className="required-asterisk">*</span>
                  <FontAwesomeIcon
                    icon={faInfoCircle}
                    onMouseEnter={() => setSheetnameTooltipVisible(true)}
                    onMouseLeave={() => setSheetnameTooltipVisible(false)}
                    className="upload-popup-info-icon"
                  />
                  {sheetnametooltipVisible && (
                    <div className="upload-sheetname-tooltip">
                      Please select the sheet name from your Excel file
                    </div>
                  )}
                </label>
                <select
                  value={selectedSheetName}
                  onChange={(e) => {
                    const selectedOption = { value: e.target.value };
                    handleSheetNameChange(selectedOption);
                  }}
                  className="input-field"
                  required
                >
                  <option value="">-- Select SheetName --</option>
                  {sheetname.map((sheetName, index) => (
                    <option key={index} value={sheetName}>
                      {sheetName}
                    </option>
                  ))}
                </select>
              </div>

              <div className="upload-popup-form-group">
                <label
                  style={{ position: "relative", display: "inline-block" }}
                >
                  Header Row Number<span className="required-asterisk">*</span>
                  <FontAwesomeIcon
                    icon={faInfoCircle}
                    onMouseEnter={() => setHeaderTooltipVisible(true)}
                    onMouseLeave={() => setHeaderTooltipVisible(false)}
                    className="upload-popup-info-icon"
                  />
                  {headertooltipVisible && (
                    <div className="upload-header-row-tooltip">
                      Please select the row number that contains the column
                      headers
                    </div>
                  )}
                </label>
                <div className="header-row-container">
                  <select
                    value={selectedHeader}
                    onChange={handleHeaderChange}
                    className="input-field"
                    required
                  >
                    <option value="">-- Select Header --</option>
                    {[...Array(10).keys()].map((num) => (
                      <option key={num + 1} value={num + 1}>
                        {num + 1}
                      </option>
                    ))}
                  </select>
                  {isLoading && (
                    <div className="popupform-small-loader">
                      <div className="popupform-loader-circle"></div>
                    </div>
                  )}
                </div>
              </div>
            </>
          )}

          {documentType === "RCM" &&
            selectedSheetName &&
            columns.length > 0 && (
              <div className="upload-popup-form-group">
                <label
                  style={{ position: "relative", display: "inline-block" }}
                >
                  Select Control Column
                  <span className="required-asterisk">*</span>
                  <FontAwesomeIcon
                    icon={faInfoCircle}
                    onMouseEnter={() => setColumnTooltipVisible(true)}
                    onMouseLeave={() => setColumnTooltipVisible(false)}
                    className="upload-popup-info-icon"
                  />
                  {columntooltipVisible && (
                    <div className="upload-columnname-tooltip">
                      Please select the columns that contain control information
                    </div>
                  )}
                </label>
                <div className="select-columns-container">
                  <MultiSelectDropdown
                    optionsList={columns}
                    placeholder="-- Select Columns --"
                    onSelectionChange={(selectedOptions) =>
                      handleColumnChange(selectedOptions)
                    }
                    selectedOptions={selectedColumns}
                  />
                </div>
              </div>
            )}

          <div className="upload-popup-submit-cancel-buttons">
            <button
              type="button"
              onClick={handleClose}
              style={{ backgroundColor: "#ccc", cursor: "pointer" }}
              className="upload-popup-cancel-button"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isUploadDisabled}
              style={{
                backgroundColor: isUploadDisabled ? "#a1cacd" : "#3f9ba1",
                cursor: isUploadDisabled ? "not-allowed" : "pointer",
              }}
              className="upload-popup-submit-button"
            >
              Upload{" "}
              {uploadedFiles.length > 0 &&
                `(${uploadedFiles.length} file${
                  uploadedFiles.length > 1 ? "s" : ""
                })`}
            </button>
          </div>
          {/* <button 
            type="submit" 
            disabled={isUploadDisabled} 
            style={{ backgroundColor: isUploadDisabled ? "#ccc" : "#3f9ba1", cursor: isUploadDisabled ? "not-allowed" : "pointer" }} 
            className="upload-popup-submit-button">
            Upload {uploadedFiles.length > 0 && `(${uploadedFiles.length} file${uploadedFiles.length > 1 ? 's' : ''})`}
          </button> */}
        </form>
      </div>
    </div>
  );
};

export default PopupForm;
