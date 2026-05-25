import React, { useState, useRef, useEffect, Component, useMemo } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faTrash } from "@fortawesome/free-solid-svg-icons";
import MobileMenu from "./MobileMenu";
import ReactMarkdown from "react-markdown";
import "./Chat.css";
import DatePicker from "react-datepicker";
import "react-datepicker/dist/react-datepicker.css";
import { DataSet } from "vis-data";
import { Network } from "vis-network";
import { readString } from "react-papaparse";
import { faVolumeUp } from "@fortawesome/free-solid-svg-icons";
import { faMicrophone } from "@fortawesome/free-solid-svg-icons";
import { faCircleNotch } from "@fortawesome/free-solid-svg-icons";
import { FaRegUser } from "react-icons/fa6";
import { useParams } from "react-router-dom";
import { format } from "date-fns";
import { DataGrid, GridToolbarExport } from "@mui/x-data-grid";
import Modal from "./Modal";
import axios from "axios";
import { useCallback } from "react";
import debounce from "lodash.debounce";
import { Document, Page } from "react-pdf";
import Plot from "react-plotly.js";
import PdfModalPage from "./PdfModalPage";
import {
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  OutlinedInput,
  Checkbox,
  ListItemText,
  Chip,
  Button,
  IconButton,
} from "@mui/material";
import CloseIcon from "@mui/icons-material/Close";
import { faArrowDown } from "@fortawesome/free-solid-svg-icons";
import { Viewer } from "@react-pdf-viewer/core";
import { defaultLayoutPlugin } from "@react-pdf-viewer/default-layout";
import "@react-pdf-viewer/core/lib/styles/index.css";
import "@react-pdf-viewer/default-layout/lib/styles/index.css";
import {
  FaQuestionCircle,
  FaChartBar,
  FaExchangeAlt,
  FaListAlt,
  FaClipboardCheck,
  FaFileAlt,
  FaInfoCircle,
} from "react-icons/fa";
import DOMPurify from "dompurify";
import { faPaperclip } from "@fortawesome/free-solid-svg-icons";
import PopupForm from "./PopupForm";
import { ToastContainer, toast } from "react-toastify";
import "react-toastify/dist/ReactToastify.css";
import MultiSelectDropdown from '../Admin/Multiselectdropdown';
import CompareDocumentComponent from "./compare_doc"
import Tooltip from "@mui/material/Tooltip";
import config from "../../config";
import Fuse from 'fuse.js';
import { FiLogOut } from "react-icons/fi"; 
import { FaUserShield } from "react-icons/fa";
import { BsClipboardData } from "react-icons/bs"; 
import eyeIcon from "../../assets/eye.svg";
import { faInfoCircle , faCalendarAlt, faChevronDown} from '@fortawesome/free-solid-svg-icons';
import DataIngestionComponent from './DataIngestionComponent';
import {
  ThumbsUp,
  ThumbsDown,
  Star,
} from "lucide-react";
import { FaAngleLeft, FaAngleRight, FaPlus, FaRobot, FaGlobe ,FaSearch,FaUpload} from "react-icons/fa";
import { BiSearchAlt } from "react-icons/bi"; 
import { AiOutlineFileText } from "react-icons/ai";
import Typo from "typo-js";
import IngestionProgress from "./IngestionProgress";
import RcmTablePage from "./RcmTablePage";
import DocumentViewerPopup from './DocumentViewerPopup';

const ChatUI = () => {
  const urlParams = new URLSearchParams(window.location.href);
  const obj = Object.fromEntries(urlParams);
  // var cir_number = obj['https://complieaze.ai/chat?circular_number']
  var cir_date = obj["date"];

  // if (typeof cir_date === 'undefined') {
  //   var circularNumber = `/circular ${cir_number}`
  // } else {
  //   var circularNumber = `/circular ${cir_number} ${cir_date}`
  // }
  // if (typeof cir_number === 'undefined') {
  //   var circularNumber = '';
  // }
  const [ingestionInProgress, setIngestionInProgress] = useState(false);
  const [graphIngestionInProgress, setGraphIngestionInProgress] = useState(false);
  const [cachedGraphProgress, setCachedGraphProgress] = useState(null);
  const [showGraphProgressModal, setShowGraphProgressModal] = useState(false);
  const [browseInputText, setBrowseInputText] = useState("");
  const [messages, setMessages] = useState([]);
  const [chatHistory, setChatHistory] = useState([]);
  const [inputText, setInputText] = useState("");
  const [hintText, setHintText] = useState("");
  const [userMessage, setUserMessage] = useState([]);
  const [isLoading, setLoading] = useState(false);
  const [isBrowseLoading, setBrowseLoading] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [isFormLoading, setFormLoading] = useState(false);
  const [activeChatIndex, setActiveChatIndex] = useState(null);
  const chatContainerRef = useRef(null);
  const [isLogoutVisible, setIsLogoutVisible] = useState(false);
  const [isPromptMode, setIsPromptMode] = useState(true); 
  const [isMobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [suggestions, setSuggestions] = useState([]);
  const [responseData, setResponseData] = useState(null);
  const [suggestionsVisible, setSuggestionsVisible] = useState(false);
  const [selectedTopic, setSelectedTopic] = useState("");
  const [selectedOption, setSelectedOption] = useState("Context");
  const [apiResponse, setApiResponse] = useState([]);
  const [viewMode, setViewMode] = useState("list");
  const [dimension, setDimension] = useState("2D");
  // const [showRegulatorForm, setShowRegulatorForm] = useState(false);
  const [pdfmodalOpen, setpdfModalOpen] = useState(false);
  const [selectedPdfUrl, setSelectedPdfUrl] = useState("");
  const [showMore, setShowMore] = useState(false);
  const [currentPage, setCurrentPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(10);
  const [totalDataCount, setTotalDataCount] = useState(0);
  const [noDataMessage, setNoDataMessage] = useState("");
  const [regulators, setRegulators] = useState([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [modalData, setModalData] = useState(null);
  const [isRecording, setIsRecording] = useState(false);
  const [showRegulatorForm, setShowRegulatorForm] = useState(false);
  const [topicsByRegulator, setTopicsByRegulator] = useState({});
  const [errorMessage, setErrorMessage] = useState(null);
  const [isErrorModalOpen, setIsErrorModalOpen] = useState(false);
  const [isUserProfileDropdownOpen, setIsUserProfileDropdownOpen] = useState(false);
  const [isCommentFormOpen, setIsCommentFormOpen] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [transcript, setTranscript] = useState("");
  const colors = ["orange", "white", "green"];
  const dotStyle = { marginRight: "5px" };
  const [dotSequence, setDotSequence] = useState(0);
  const [isSelectAll, setIsSelectAll] = useState(false);
  const [fetchAudioTrigger, setFetchAudioTrigger] = useState(false);
  const [selectedRegulator, setSelectedRegulator] = useState([]);
  const [availableTopics, setAvailableTopics] = useState([]);
  const [selectedTopics, setSelectedTopics] = useState([]);
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);
  const [isPopupOpen, setIsPopupOpen] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [selectedMode, setSelectedMode] = useState("prompt");
  const [publicregulatorList, setpublicRegulatorList] = useState([]);
  const [chatApiResponse, setchatApiResponse] = useState([]);
  const [lastMessage, setLastMessage] = useState({ question: "", answer: "" });
  const [expandedRows, setExpandedRows] = useState({});
  const [correctResponse, setCorrectResponse] = useState([]);
  const [ishistoryLoading, sethistoryLoading] = useState(false);
  const [ContentType, setContentType] = useState([]);
  const [fileUploadVisible, setFileUploadVisible] = useState(false);
  const [compareButtonVisible, setCompareButtonVisible] = useState(false);
  const [file1, setFile1] = useState(null);
  const [file2, setFile2] = useState(null);
  const [file1Name, setFile1Name] = useState("");
  const [file2Name, setFile2Name] = useState("");
  const [files, setFiles] = useState([]);
  const [comparisonResponse, setComparisonResponse] = useState([]); 
  const [CompareErrorMessage, setCompareErrorMessage] = useState(null);
  const [resultData, setResultData] = useState([]);
  const [docData, setDocData] = useState(null);
  const [circularSuggestions, setCircularSuggestions] = useState([]);
  const [questionSuggestions, setQuestionSuggestions] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [chatSearchTerm, setChatSearchTerm] = useState('');
  const [isCollapsed, setIsCollapsed] = useState(true);  const [showIngestionPopup, setShowIngestionPopup] = useState(false); 
  const [compareSelection, setCompareSelection] = useState([]);
  const recognitionRef = useRef(null)
  const [selectedRows, setSelectedRows] = useState([]);
  const [selectedRowIds, setSelectedRowIds] = useState([]);
  const [sonarStartDate, setSonarStartDate] = useState("");
  const [sonarEndDate, setSonarEndDate] = useState("");
  const [contextSize, setContextSize] = useState("high");
  const [selectionRefreshKey, setSelectionRefreshKey] = useState(0);
  const [chatMode, setChatMode] = useState("advanced"); 
  const [showStartDate, setShowStartDate] = useState(false);
  const [showEndDate, setShowEndDate] = useState(false);
  const [showContextDropdown, setShowContextDropdown] = useState(false);
  const [openImage, setOpenImage] = useState(false);
  const [highlightData, setHighlightData] = useState(null);
  const [isHighlightLoading, setIsHighlightLoading] = useState(false);
  const [tokenUsage, setTokenUsage] = useState(null);
  const [subscriptionPlan, setSubscriptionPlan] = useState(null);
  const [domains, setDomains] = useState([]);
  const [selectedDomains, setSelectedDomains] = useState([]);
  const [showDomainDropdown, setShowDomainDropdown] = useState(false);
  const [domainSearch, setDomainSearch] = useState("");
  const [customDomain, setCustomDomain] = useState("");
  const domainDropdownRef = useRef(null);
const [selectedDocuments, setSelectedDocuments] = useState([]); 
const [dictionary, setDictionary] = useState(null);
const [spellingSuggestions, setSpellingSuggestions] = useState([]);
const [misspelledWord, setMisspelledWord] = useState("");
const [regulator, setRegulator] = useState("");
const [searchMode, setSearchMode] = useState("DOCUMENT"); 
const [showActionDropdown, setShowActionDropdown] = useState(false);
const [selectedAction, setSelectedAction] = useState("");
const [selectedRowsData, setSelectedRowsData] = useState([]);
const [isRCMTitlePopupOpen, setIsRCMTitlePopupOpen] = useState(false);
const [rcmTitle, setRcmTitle] = useState("");
const [selectedRCMDocType, setSelectedRCMDocType] = useState("SOP"); 
const [popupOpen, setPopupOpen] = useState(false);
const [selectedDocumentId, setSelectedDocumentId] = useState(null);
const [haveAccess, setHaveAccess] = useState(false);
const [isDarkMode, setIsDarkMode] = useState(false);
const selectedCircularRef = useRef(null);

  const openPdfInModal = (pdfUrl) => {
    setSelectedPdfUrl(pdfUrl);
    setpdfModalOpen(true);
  };

  const closePdfModal = () => {
    setSelectedPdfUrl("");
    setpdfModalOpen(false);
  };

  useEffect(() => {
    async function loadDictionary() {
      try {
        const aff = await fetch("/dictionaries/en_US.aff").then((res) => res.text());
        const dic = await fetch("/dictionaries/en_US.dic").then((res) => res.text());
        const dict = new Typo("en_US", aff, dic, { platform: "any" });
        setDictionary(dict);
      } catch (err) {
        console.error("Failed to load dictionary:", err);
      }
    }
    loadDictionary();
  }, []);

  const handleFirstDropdownChange = (event) => {
    setSelectedTopic(event.target.value);
  };

  const handleSecondDropdownChange = (event) => {
    setSelectedOption(event.target.value);
  };

  const handleCircularNumberClick = (circularString) => {
    const cleanedCircular = circularString.trim();
  selectedCircularRef.current = cleanedCircular; 
  handleSendMessage(`/summary ${cleanedCircular}`);
    setIsPromptMode(true);
    scrollToBottom();
  };

  const handleReferencesButtonClick = () => {
    if (selectedCircularRef.current) {
      handleSendMessage(`/references ${selectedCircularRef.current}`);
    }
  };
  
  const handleChangesButtonClick = () => {
    if (selectedCircularRef.current) {
      handleSendMessage(`/changes ${selectedCircularRef.current}`);
    }
  };
  
  const handleChecklistButtonClick = () => {
    if (selectedCircularRef.current) {
      handleSendMessage(`/checklist ${selectedCircularRef.current}`);
    }
  };

  const handleCancelSearch = () => {
    if (controllerRefBrowse.current) controllerRefBrowse.current.abort();
    if (controllerRefSend.current) controllerRefSend.current.abort();
    setLoading(false);
    setBrowseLoading(false);
  };
  
  const handleBrowseInputChange = (event) => {
    setBrowseInputText(event.target.value);
  };
  const handleClearSearch = () => {
    setSelectedTopic("");
    setStartDate(null);
    setEndDate(null);
    setSelectedOption("Context");
    setBrowseInputText("");
  };

  const controllerRefBrowse = useRef(null);
  const handlePaginationChange = debounce((model) => {
    console.log("Pagination model changed:", model);
    const { page, pageSize } = model;
    setCurrentPage(page);
    setRowsPerPage(pageSize);
    handleBrowseSubmit1(page, pageSize);
  }, 300);

  const handleBrowseSubmit = async (mode) => {

    if (controllerRefBrowse.current) {
      controllerRefBrowse.current.abort();
    }

    controllerRefBrowse.current = new AbortController();
    const signal = controllerRefBrowse.current.signal;
    setCurrentPage(0);
    setBrowseLoading(true);

    const payload = {
      pageSize: rowsPerPage,
      currentPage: 1,
    };
    // Use the current searchMode state if mode parameter is not provided or is invalid
    const effectiveMode = mode || searchMode;
    if (effectiveMode === "RCM") {
      payload.process_doc_type = "rcm";
    }

    // if (mode === "RCM_for_Transcript") {
    //   payload.process_doc_type = "rcm_for_transcript";
    // }
    
  
    if (selectedTopic) payload.topic = selectedTopic;
    if (startDate) payload.startDate = format(startDate, "dd-MM-yyyy");
    if (endDate) payload.endDate = format(endDate, "dd-MM-yyyy");
    if (selectedOption && browseInputText) {
      let inputText = browseInputText;
      if (selectedOption.toLowerCase().replace(/ /g, "_") === "circular_number") {
        inputText = inputText.replace(/\\n/g, "\n");
      }
      payload[selectedOption.toLowerCase().replace(/ /g, "_")] = inputText;
    }
    setBrowseLoading(true);
    setApiResponse([]);
    setNoDataMessage("");
    try {
      const response = await axios.post(config.BROWSE_DOCUMENT, payload, { signal });
      const responseData = response.data;
  
      if (Array.isArray(responseData) && responseData.length > 0) {
        const { total_count, have_access } = responseData[0];
        setTotalDataCount(total_count || 0);
        setHaveAccess(have_access === true);
      }
  
      if (typeof responseData === "string") {
        setNoDataMessage(responseData);
        setApiResponse([]);
        setHaveAccess(false);
      } else if (
        Array.isArray(responseData) &&
        responseData.length === 1 &&
        typeof responseData[0] === "string"
      ) {
        setNoDataMessage(responseData[0]);
        setApiResponse([]);
        setHaveAccess(false);
      } else if (Array.isArray(responseData) && responseData.length === 0) {
        setNoDataMessage("No documents found matching the search criteria.");
        setApiResponse([]);
        setHaveAccess(false);
      } else if (responseData.status === 403) {
        toast.error("You don't have access to this regulator.");
        setHaveAccess(false);
      } else {
        setApiResponse(responseData);
        // Check have_access from first object if it's an array
        if (Array.isArray(responseData) && responseData.length > 0 && responseData[0].have_access === true) {
          setHaveAccess(true);
        } else {
          setHaveAccess(false);
        }
      }
    } catch (error) {
      if (error.name === "CanceledError") {
        console.log("Request canceled");
      } else {
        console.error("Error submitting browse data:", error);
        setNoDataMessage("An error occurred while searching for documents.");
      }
    } finally {
      setBrowseLoading(false);
    }
  };


  const handleBrowseSubmit3 = async (modeOverride = null) => {
    setBrowseLoading(true);

    if (controllerRefBrowse.current) {
      controllerRefBrowse.current.abort();
    }

    controllerRefBrowse.current = new AbortController();
    const signal = controllerRefBrowse.current.signal;
    const currentMode = Array.isArray(modeOverride)
    ? modeOverride[0]
    : modeOverride;

    setCurrentPage(0);

    const payload = {
      pageSize: rowsPerPage,
      currentPage: 1,
      ...(currentMode === "rcm" && { process_doc_type: "rcm" }),
    };
    // if (currentMode === "RCM") {
    //   payload.process_doc_type = "rcm";_name
    // }
    // else{
    //   payload.process_doc_type ="auditor_checklist"
    // }
  
    if (selectedTopic) payload.topic = selectedTopic;
    if (startDate) payload.startDate = format(startDate, "dd-MM-yyyy");
    if (endDate) payload.endDate = format(endDate, "dd-MM-yyyy");
    if (selectedOption && browseInputText) {
      let inputText = browseInputText;
      if (selectedOption.toLowerCase().replace(/ /g, "_") === "circular_number") {
        inputText = inputText.replace(/\\n/g, "\n");
      }
      payload[selectedOption.toLowerCase().replace(/ /g, "_")] = inputText;
    }
    setBrowseLoading(true);
    setApiResponse([]);
    setNoDataMessage("");
    try {
      const response = await axios.post(config.BROWSE_DOCUMENT, payload, { signal });
      const responseData = response.data;
  
      if (Array.isArray(responseData) && responseData.length > 0) {
        const { total_count, have_access } = responseData[0];
        setTotalDataCount(total_count || 0);
        setHaveAccess(have_access === true);
      }
  
      if (typeof responseData === "string") {
        setNoDataMessage(responseData);
        setApiResponse([]);
        setHaveAccess(false);
      } else if (
        Array.isArray(responseData) &&
        responseData.length === 1 &&
        typeof responseData[0] === "string"
      ) {
        setNoDataMessage(responseData[0]);
        setApiResponse([]);
        setHaveAccess(false);
      } else if (Array.isArray(responseData) && responseData.length === 0) {
        setNoDataMessage("No documents found matching the search criteria.");
        setApiResponse([]);
        setHaveAccess(false);
      } else if (responseData.status === 403) {
        toast.error("You don't have access to this regulator.");
        setHaveAccess(false);
      } else {
        setApiResponse(responseData);
        // Check have_access from first object if it's an array
        if (Array.isArray(responseData) && responseData.length > 0 && responseData[0].have_access === true) {
          setHaveAccess(true);
        } else {
          setHaveAccess(false);
        }
      }
    } catch (error) {
      if (error.name === "CanceledError") {
        console.log("Request canceled");
      } else {
        console.error("Error submitting browse data:", error);
        setNoDataMessage("An error occurred while searching for documents.");
      }
    } finally {
      setBrowseLoading(false);
    }
  };
  
  const handleBrowseSubmit1 = async (page = 0, pageSize = rowsPerPage) => {
    console.log("Fetching data for page:", page + 1);
    
    controllerRefBrowse.current = new AbortController();
    const signal = controllerRefBrowse.current.signal;
    
    const payload = {
      pageSize,
      currentPage: page + 1, 
    };
    if (searchMode === "RCM") {
      payload.process_doc_type = "rcm";
    }
    if (selectedTopic) payload.topic = selectedTopic;
    if (startDate) payload.startDate = format(startDate, "dd-MM-yyyy");
    if (endDate) payload.endDate = format(endDate, "dd-MM-yyyy");
    
    if (selectedOption && browseInputText) {
      let inputText = browseInputText;
      if (selectedOption.toLowerCase().replace(/ /g, "_") === "circular_number") {
        inputText = inputText.replace(/\\n/g, "\n");
      }
      payload[selectedOption.toLowerCase().replace(/ /g, "_")] = inputText;
    }

    setBrowseLoading(true);
    setApiResponse([]);
    setNoDataMessage("");

    try {
      const response = await axios.post(config.BROWSE_DOCUMENT, payload, { signal });
      const responseData = response.data;

      if (Array.isArray(responseData) && responseData.length > 0) {
        const { total_count, have_access } = responseData[0];
        setTotalDataCount(total_count || 0);
        setHaveAccess(have_access === true);
      }

      if (typeof responseData === "string") {
        setNoDataMessage(responseData);
        setApiResponse([]);
        setHaveAccess(false);
      } else if (
        Array.isArray(responseData) &&
        responseData.length === 1 &&
        typeof responseData[0] === "string"
      ) {
        setNoDataMessage(responseData[0]);
        setApiResponse([]);
        setHaveAccess(false);
      } else if (Array.isArray(responseData) && responseData.length === 0) {
        setNoDataMessage("No documents found matching the search criteria.");
        setApiResponse([]);
        setHaveAccess(false);
      } else if (responseData.status === 403) {
        toast.error("You don't have access to this regulator.");
        setHaveAccess(false);
      } else {
        setApiResponse(responseData);
        // Check have_access from first object if it's an array
        if (Array.isArray(responseData) && responseData.length > 0 && responseData[0].have_access === true) {
          setHaveAccess(true);
        } else {
          setHaveAccess(false);
        }
      }
    } catch (error) {
      if (error.name === "CanceledError") {
        console.log("Request canceled");
      } else {
        console.error("Error submitting browse data:", error);
        setNoDataMessage("An error occurred while searching for documents.");
      }
    } finally {
      setBrowseLoading(false);
    }
  };

 
  const generateSecureRandom = () => {
    const array = new Uint32Array(1);
    window.crypto.getRandomValues(array);
    return array[0] / (0xffffffff + 1);
  };

  const generateDummyEmbeddings = (numPoints) => {
    const embeddings2D = Array.from({ length: numPoints }, () => [
      generateSecureRandom(),
      generateSecureRandom(),
    ]);

    const embeddings3D = Array.from({ length: numPoints }, () => [
      generateSecureRandom(),
      generateSecureRandom(),
      generateSecureRandom(),
    ]);

    return { embeddings2D, embeddings3D };
  };

  const graphData = generateDummyEmbeddings(apiResponse.length);

  const toggleDimension = () => {
    setDimension(dimension === "2D" ? "3D" : "2D");
  };
  const formRef = useRef(null);

  const handleOutsideClick = (event) => {
    if (formRef.current && !formRef.current.contains(event.target)) {
      handleCloseForm();  
    }
  };

  const handleOpenDocument = (pdfUrl) => {
    setSelectedPdfUrl(pdfUrl);
    setPopupOpen(true);
  };

  const generateBtnStyle = {
    padding: "4px 10px",
    fontSize: "12px",
    borderRadius: "6px",
    border: "none",
    background: "#4fc2c9",
    color: "white",
    cursor: "pointer",
    width: "80px",
  };
  
  const actionBtnStyle = {
    padding: "4px 8px",
    fontSize: "12px",
    fontWeight: 500,
    borderRadius: "4px",
    border: "none",
    background: "transparent",
    // color: "#4fc2c9",
    cursor: "pointer",
    width: "auto",
    minWidth: "50px",
    textAlign: "center",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    fontFamily: "'Manrope', sans-serif",
    transition: "color 0.2s ease",
  };

  const handleShowRCM = (circularNumber, id, isBatchEntry = false, batchDocumentIds = null) => {
    if (!circularNumber) {
      console.error("Circular number missing for this row.");
      return;
    }

    const cleaned = circularNumber.trim();
    selectedCircularRef.current = cleaned;
    setIsPromptMode(true);
    handleSendMessage1(`/rcm ${cleaned}`, id, isBatchEntry, batchDocumentIds);
    scrollToBottom();
  };
  const handleShowChecklist = (circularNumber) => {
    if (!circularNumber) {
      console.error("Circular number missing for this row.");
      return;
    }
  
    const cleaned = circularNumber.trim();
    selectedCircularRef.current = cleaned;
    setIsPromptMode(true);
    handleSendMessage(`/checklist ${cleaned}`);
    scrollToBottom();
  };
  const browseTimeoutRef = useRef(null);
  const debouncedBrowseSubmit = (mode) => {
    // Clear previous debounce
    if (browseTimeoutRef.current) {
      clearTimeout(browseTimeoutRef.current);
    }
  
    browseTimeoutRef.current = setTimeout(() => {
      handleBrowseSubmit(mode);
    }, 400); 
  };

  const handleBulkRCMGenerateWithTitle = () => {
    if (!rcmTitle.trim()) {
      toast.error("Please enter RCM title");
      return;
    }
  
    const idList = selectedRowsData.map(row => row.id).join(',');
    const circularNumberList = selectedRowsData
      .map(row => row.circularNumber)
      .join(',');
    
  
    handleGenerateRequest({
      userInput: `/rcm ${circularNumberList}`,
      documentType: selectedRCMDocType,
      circularNumber: circularNumberList,
      column: "rcm_status",
      id: idList,
      rcm_title: rcmTitle.trim(),  
      rcm_name: rcmTitle.trim(),
    });
  
  
    setIsRCMTitlePopupOpen(false);
    setRcmTitle("");
    setSelectedRows([]);
    setSelectedRowsData([]);  
  };


  useEffect(() => {
    const handleClickOutside = (event) => {
      if (
        domainDropdownRef.current &&
        !domainDropdownRef.current.contains(event.target)
      ) {
        setShowDomainDropdown(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);
  

  // Add useEffect to listen for ingestion status changes
useEffect(() => {
  let interval;

  const checkIngestionStatus = async () => {
    try {
      // Fetch both APIs in parallel
      const [ingestionResponse, graphResponse] = await Promise.all([
        fetch(config.INGESTION_PROGRESS),
        fetch(config.GRAPH_INGESTION_PROGRESS)
      ]);

      const data = await ingestionResponse.json();

      // Check if either database_ingestion or azure_search_migration is in progress
      const databaseInProgress = data.database_ingestion?.status === 'in_progress';
      const azureInProgress = data.azure_search_migration?.status === 'in_progress';

      if (databaseInProgress || azureInProgress) {
        setIngestionInProgress(true);
      } else {
        // Both completed or not started
        const databaseCompleted = data.database_ingestion?.status === 'completed';
        const azureCompleted = data.azure_search_migration?.status === 'completed';

        setIngestionInProgress(false);

        // Stop polling when both are complete
        if (databaseCompleted && azureCompleted && interval) {
          clearInterval(interval);
        }
      }

      // Check graph ingestion status separately
      if (graphResponse.ok) {
        const graphData = await graphResponse.json();
        const graphInProgress = graphData.status === 'in_progress' || graphData.status === 'not_started';
        const graphCompleted = graphData.status === 'completed';

        setGraphIngestionInProgress(graphInProgress);

        // Cache graph progress data for modal display
        setCachedGraphProgress(graphData);

        // Stop polling graph when complete
        if (graphCompleted && interval) {
          clearInterval(interval);
        }
      } else {
        setGraphIngestionInProgress(false);
        setCachedGraphProgress(null);
      }
    } catch (err) {
      console.error('Error checking ingestion status:', err);
      setIngestionInProgress(false);
      setGraphIngestionInProgress(false);
    }
  };

  checkIngestionStatus();
  interval = setInterval(checkIngestionStatus, 60000);

  return () => {
    if (interval) {
      clearInterval(interval);
    }
  };
}, []);

  // Update chatPlaceholder when ingestionInProgress or graphIngestionInProgress changes
  useEffect(() => {
    // Only update if chatPlaceholder is currently showing the buttons (not empty)
    if (chatPlaceholder && typeof chatPlaceholder === 'object') {
      setChatPlaceholder(placeholderText());
    }
  }, [ingestionInProgress, graphIngestionInProgress]);

  useEffect(() => {
    if (!config.SAAS_DEPLOYMENT) return;
  
    const intervalId = setInterval(async () => {
      try {
        const res = await fetch(config.SESSION_VALIDATION, {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
          },
        });
  
        if (!res.ok) throw new Error('Failed to validate session');
  
        const data = await res.json();
  
        if (data.status === true) {
          console.log('Session is valid, continuing to monitor...');
        }
  
        if (data.status === false) {
          clearInterval(intervalId);
  
          // Check the reason for logout
          if (data.reason === "session_cleared" || data.reason === "session_deactivated") {
            console.log('Session deactivated by another tab, redirecting...');
            window.location.href = "/";
          } else {
            console.log('Session invalid, starting full logout process...');
  
            // Perform full logout process
            const authTypeResponse = await fetch(config.LOGOUT_API, {
              method: "POST",
              credentials: "include",
            });
            // ... rest of logout logic
          }
        }
      } catch (error) {
        console.error('Error validating session:', error);
      }
    }, 5000);
  
    return () => clearInterval(intervalId);
  }, []);
  
  
  const fetchUserTokenUsage = async () => {
    if (!config.SAAS_DEPLOYMENT) return; // 🔒 safeguard
  
    try {
      const res = await fetch('/get_user_token_usage', {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
  
      if (!res.ok) throw new Error('Failed to fetch token usage');
      const data = await res.json();
  
      setTokenUsage(data.token_usage);
      setSubscriptionPlan(data.subscription_name);
    } catch (error) {
      console.error('Error fetching token usage:', error);
    }
  };
  
  
  useEffect(() => {
    if (config.SAAS_DEPLOYMENT) {
      fetchUserTokenUsage();
    }
  }, []);
  
  

  useEffect(() => {
    document.addEventListener('mousedown', handleOutsideClick);
    return () => {
      document.removeEventListener('mousedown', handleOutsideClick);
    };
  }, []);
  const graphLayout2D = {
    title: "Document Similarity Graph",
    autosize: true,
    margin: {
      l: 60,
      r: 60,
      b: 50,
      t: 70,
      pad: 10,
    },
    xaxis: { title: "Dimension 1" },
    yaxis: { title: "Dimension 2" },
  };

  const graphLayout3D = {
    title: "Document Similarity Graph",
    autosize: true,
    margin: {
      l: 60,
      r: 60,
      b: 50,
      t: 70,
      pad: 10,
    },
    scene: {
      xaxis: { title: "Dimension 1" },
      yaxis: { title: "Dimension 2" },
      zaxis: { title: "Dimension 3" },
    },
  };

  const suggestionIndexRef = useRef(-1);
  const [selectedSuggestionIndex, setSelectedSuggestionIndex] = useState(-1);
  const inputRef = useRef(null);

  const handleButtonClick = (commandText) => {
    setInputText(commandText);
    setChatPlaceholder("");
  };
  const getButtonClass = (type) => {
    const isSaasDisabled = config.SAAS_DEPLOYMENT && type !== "checklist";
    // Changes and References need both ingestion and graph ingestion to be complete
    const needsGraphComplete = type === "changes" || type === "references";
    const isDisabled = isSaasDisabled || ingestionInProgress || (needsGraphComplete && graphIngestionInProgress);
    return `box ${isDisabled ? "disabled-box" : ""}`;
  };


  const placeholderText = () => {
    const regulatorExamples = {
      RBI: "DOR.STR.REC.34/21.04.048/2025-26",
      SEBI: "SEBI/HO/AFD/AFD-POD-3/P/CIR/2025/71",
      IRDAI: "IRDAI/HLT/CIR/GDL/31/01/2024",
      NPCI: "NPCI/UPI/OC/201A/2025-26",
      FSDC: "Filling up two vacancy of Dy Director in Department of Economic Affairs, Ministry of Finance, on deputation basis",
      IBBI: "Circular - Mandatory Use of Baanknet (formerly eBKray) Auction Platform for Liquidation",
      NFRA: "Order in the matter of Sanwaria Consumer Limited against CA Santosh Deshmukh for FY 2017-18",
    };
  
    const selectedExample =
      regulatorExamples[regulator?.toUpperCase()] ||
      regulatorExamples["RBI"];

      console.log(selectedExample)
  
    return (
      <div className="containerr">
        <div className="row1">
          <button className={getButtonClass("question")}
          disabled={ingestionInProgress || (config.SAAS_DEPLOYMENT && "question" !== "checklist")}
          onClick={() => handleSendMessage("/question How often should IRRBB guidelines be reviewed?")}>
            <img
              src="/question-icon.png"
              alt="Question Icon"
              className="icon"
            />
            <h4>Question</h4>
            <img src="/info.png" alt="Info Icon" className="info-icon" />
            <span className="header-tooltip">
              <ul>
                <li>
                  <strong>Description:</strong> Get an answer to your query
                  resolved along with appropriate references
                </li>
                <li>
                  <strong>Syntax:</strong>{" "}
                  <span className="clickable-link">/question</span>&nbsp;
                  <span style={{ color: "inherit" }}>&lt;user_query&gt;</span>
                </li>
                <li>
                  <strong>Example:</strong>{" "}
                  <span className="clickable-link">
                    /question How often should IRRBB guidelines be reviewed?
                  </span>
                </li>
                <li>
                  <strong>Natural Language example:</strong> How often should
                  IRRBB guidelines be reviewed?
                </li>
              </ul>
            </span>
          </button>
          <Tooltip
            title={graphIngestionInProgress ? (cachedGraphProgress?.status === 'not_started' ? "Graph Database ingestion not started yet — please wait until it completes." : "Graph Database ingestion is in progress — please wait until it completes.") : ""}
            arrow
            placement="top"
          >
            <span>
              <button className={getButtonClass("references")}
              disabled={ingestionInProgress || graphIngestionInProgress || (config.SAAS_DEPLOYMENT && "references" !== "checklist")}
              onClick={() =>
                handleSendMessage(`/references ${selectedExample}`)
              }
              >

                <img
                  src="/references-icon.png"
                  alt="Question Icon"
                  className="icon"
                />
                <h4>References</h4>
                <img src="/info.png" alt="Info Icon" className="info-icon" />
                <span className="header-tooltip">
                  <ul>
                    <li>
                      <strong>Description:</strong> Get an interactive graph showing
                      the references made by a particular circular
                    </li>
                    <li>
                      {/* <strong>Syntax:</strong> /references &lt;circular_number&gt; */}
                      <strong>Syntax:</strong>{" "}
                      <span
                        className="clickable-link"
                        // onClick={() => setInputText("/references")}
                        // style={{ color: "blue", cursor: "pointer", textDecoration: "underline" }}
                      >
                        /references
                      </span>
                      <span style={{ marginLeft: "3px", color: "inherit" }}>&lt;user_query&gt;</span>
                      </li>
                    <li>
                      <strong>Example:</strong>
                      <span
                        className="clickable-link"
                        // onClick={() =>
                        //   handleSendMessage(
                        //     "/references DoR.RET.REC.59/12.01.001/2023-24"
                        //   )
                        // }
                      >
                       /references {selectedExample}
                      </span>
                    </li>
                    <li>
                      <strong>Natural Language example:</strong> What are the
                      circulars referred by circular
                      DoR.RET.REC.59/12.01.001/2023-24
                    </li>
                  </ul>
                </span>
              </button>
            </span>
          </Tooltip>
          <Tooltip
            title={graphIngestionInProgress ? (cachedGraphProgress?.status === 'not_started' ? "Graph Database ingestion not started yet — please wait until it completes." : "Graph Database ingestion is in progress — please wait until it completes.") : ""}
            arrow
            placement="top"
          >
            <span>
              <button className={getButtonClass("changes")}
              disabled={ingestionInProgress || graphIngestionInProgress || (config.SAAS_DEPLOYMENT && "changes" !== "checklist")}
              onClick={() =>
                handleSendMessage(`/changes ${selectedExample}`)
              }>

                <img src="/changes-icon.png" alt="Question Icon" className="icon" />
                <h4>Changes</h4>
                <img src="/info.png" alt="Info Icon" className="info-icon" />
                <span className="header-tooltip">
                  <ul>
                    <li>
                      <strong>Description:</strong> Get an interactive graph showing
                      the changes made by a particular circular
                    </li>
                    <li>
                      {/* <strong>Syntax:</strong> /changes &lt;circular_number&gt; */}
                      <strong>Syntax:</strong>{" "}
                      <span
                        className="clickable-link"
                        // onClick={() => setInputText("/changes")}
                        // style={{ color: "blue", cursor: "pointer", textDecoration: "underline" }}
                      >
                        /changes
                      </span>
                      &nbsp;
                      <span style={{ color: "inherit" }}>&lt;circular_number&gt;</span>
                    </li>
                    <li>
                      <strong>Example:</strong>
                      <span
                        className="clickable-link"
                        // onClick={() =>
                        //   handleSendMessage(
                        //     "/changes A.P. (DIR Series) Circular No. 13"
                        //   )
                        // }
                      >
                       /changes {selectedExample}
                      </span>
                    </li>
                    <li>
                      <strong>Natural Language example:</strong> What are the
                      changes made by circular A.P. (DIR Series) Circular No. 13
                    </li>
                  </ul>
                </span>
              </button>
            </span>
          </Tooltip>
          <button className={getButtonClass("checklist")}
          disabled={ingestionInProgress}
          onClick={() =>
            handleSendMessage(`/checklist ${selectedExample}`)
          }>

            <img src="/action-icon.png" alt="Question Icon" className="icon" />
            <h4>Checklist</h4>
            <img src="/info.png" alt="Info Icon" className="info-icon" />
            <span className="header-tooltip">
              <ul>
                <li>
                  <strong>Description:</strong> Get a table showing the action
                  items present in particular circular
                </li>
                <li>
                  <strong>Syntax:</strong>{" "}
                  <span className="clickable-link">/checklist</span>&nbsp;
                  <span style={{ color: "inherit" }}>&lt;circular_number&gt;</span>
                </li>
                <li>
                  <strong>Example:</strong>
                  <span className="clickable-link">
                    /checklist {selectedExample}
                  </span>
                </li>
                <li>
                  <strong>Natural Language example:</strong> What are action
                  items mentioned in the circular {selectedExample}
                </li>
              </ul>
            </span>
          </button>
        
          <button className={getButtonClass("circular")}
            disabled={ingestionInProgress || (config.SAAS_DEPLOYMENT && "circular" !== "checklist")}
            onClick={() =>
              handleSendMessage(`/summary ${selectedExample}`)
            }>

            <img
              src="/circular-icon.png"
              alt="Question Icon"
              className="icon"
            />
            <h4>Summary</h4>
            <img src="/info.png" alt="Info Icon" className="info-icon" />
            <span className="header-tooltip">
              <ul>
                <li>
                  <strong>Description:</strong> Get the important information about
                  a circular, an AI generated summary along with buttons to access
                  related references, changes and actions.
                </li>
                <li>
                  <strong>Syntax:</strong>{" "}
                  <span className="clickable-link">/summary</span>&nbsp;
                  <span style={{ color: "inherit" }}>&lt;circular_number&gt;</span>
                </li>
                <li>
                  <strong>Example:</strong>
                  <span className="clickable-link">
                  /summary {selectedExample}
                  </span>
                </li>
              </ul>
            </span>
          </button>
  
          {/* Compare Doc - unchanged */}
          <button
            className={getButtonClass("comparedoc")}
            onClick={() => handleSendMessage("/comparedoc")}
          >
            <img src="/circular-icon.png" alt="Compare Doc Icon" className="icon" />
            <h4>Compare Doc</h4>
            <img src="/info.png" alt="Info Icon" className="info-icon" />
            <span className="header-tooltip-compare">
              <ul>
                <li>
                  <strong>Description:</strong> Comparison between 2 documents
                </li>
                <li>
                  <strong>Syntax:</strong>{" "}
                  <span className="clickable-link">/comparedoc</span>
                </li>
                <li>
                  <strong>Example:</strong>
                  <span className="clickable-link">/comparedoc</span>
                </li>
              </ul>
            </span>
          </button>
        </div>
      </div>
    );
  };
  

  const browseplaceholderText = () => {
    return (
      <div className="containerr">
        <div className="row1">
          <Tooltip
            title={graphIngestionInProgress ? (cachedGraphProgress?.status === 'not_started' ? "Graph Database ingestion not started yet — please wait until it completes." : "Graph Database ingestion is in progress — please wait until it completes.") : ""}
            arrow
            placement="top"
          >
            <span>
              <button className={`box ${(ingestionInProgress || graphIngestionInProgress) ? 'disabled-box' : ''}`}
              disabled={ingestionInProgress || graphIngestionInProgress || selectedRows.length !== 1}
              onClick={() => {
                setIsPromptMode(true);
                setSelectedDocuments([]);
                setSelectedRows([]);
                handleSendMessage(`/references ${selectedRows[0].circularNumber}`);
              }}>

                <img
                  src="/references-icon.png"
                  alt="Question Icon"
                  className="icon"
                />
                <h4>References</h4>
                <img src="/info.png" alt="Info Icon" className="info-icon" />
                <span className="header-tooltip">
                  <ul>
                    <li>
                      <strong>Description:</strong> Get an interactive graph showing
                      the references made by a particular circular
                    </li>
                    <li>
                      {/* <strong>Syntax:</strong> /references &lt;circular_number&gt; */}
                      <strong>Syntax:</strong>{" "}
                      <span
                        className="clickable-link"
                        // onClick={() => setInputText("/references")}
                        // style={{ color: "blue", cursor: "pointer", textDecoration: "underline" }}
                      >
                        /references
                      </span>
                      <span style={{ marginLeft: "3px", color: "inherit" }}>&lt;user_query&gt;</span>
                      </li>
                    <li>
                      <strong>Example:</strong>
                      <span
                        className="clickable-link"
                        // onClick={() =>
                        //   handleSendMessage(
                        //     "/references DoR.RET.REC.59/12.01.001/2023-24"
                        //   )
                        // }
                      >
                        /references DoR.RET.REC.59/12.01.001/2023-24
                      </span>
                    </li>
                    <li>
                      <strong>Natural Language example:</strong> What are the
                      circulars referred by circular
                      DoR.RET.REC.59/12.01.001/2023-24
                    </li>
                  </ul>
                </span>
              </button>
            </span>
          </Tooltip>
          <Tooltip
            title={graphIngestionInProgress ? (cachedGraphProgress?.status === 'not_started' ? "Graph Database ingestion not started yet — please wait until it completes." : "Graph Database ingestion is in progress — please wait until it completes.") : ""}
            arrow
            placement="top"
          >
            <span>
              <button className={`box ${(ingestionInProgress || graphIngestionInProgress) ? 'disabled-box' : ''}`}
               disabled={ingestionInProgress || graphIngestionInProgress || selectedRows.length !== 1}
               onClick={() => {
                 setIsPromptMode(true);
                 setSelectedDocuments([]);
                 setSelectedRows([]);
                 handleSendMessage(`/changes ${selectedRows[0].circularNumber}`);
               }}>

                <img src="/changes-icon.png" alt="Question Icon" className="icon" />
                <h4>Changes</h4>
                <img src="/info.png" alt="Info Icon" className="info-icon" />
                <span className="header-tooltip">
                  <ul>
                    <li>
                      <strong>Description:</strong> Get an interactive graph showing
                      the changes made by a particular circular
                    </li>
                    <li>
                      {/* <strong>Syntax:</strong> /changes &lt;circular_number&gt; */}
                      <strong>Syntax:</strong>{" "}
                      <span
                        className="clickable-link"
                        // onClick={() => setInputText("/changes")}
                        // style={{ color: "blue", cursor: "pointer", textDecoration: "underline" }}
                      >
                        /changes
                      </span>
                      &nbsp;
                      <span style={{ color: "inherit" }}>&lt;circular_number&gt;</span>
                    </li>
                    <li>
                      <strong>Example:</strong>
                      <span
                        className="clickable-link"
                        // onClick={() =>
                        //   handleSendMessage(
                        //     "/changes A.P. (DIR Series) Circular No. 13"
                        //   )
                        // }
                      >
                        /changes A.P. (DIR Series) Circular No. 13
                      </span>
                    </li>
                    <li>
                      <strong>Natural Language example:</strong> What are the
                      changes made by circular A.P. (DIR Series) Circular No. 13
                    </li>
                  </ul>
                </span>
              </button>
            </span>
          </Tooltip>
          <button className={`box ${ingestionInProgress ? 'disabled-box' : ''}`}
          disabled={ingestionInProgress || selectedRows.length !== 1}
          onClick={() => {
            setIsPromptMode(true);
            setSelectedDocuments([]);
            setSelectedRows([]);
            handleSendMessage(`/checklist ${selectedRows[0].circularNumber}`);
          }}>

            <img src="/action-icon.png" alt="Question Icon" className="icon" />
            <h4>Checklist</h4>
            <img src="/info.png" alt="Info Icon" className="info-icon" />
            <span className="header-tooltip">
              <ul>
                <li>
                  <strong>Description:</strong> Get a table showing the action
                  items present in particular circular
                </li>
                <li>
                  {/* <strong>Syntax:</strong> /checklist &lt;circular_number&gt; */}
                  <strong>Syntax:</strong>{" "}
                  <span
                    className="clickable-link"
                    // onClick={() => setInputText("/checklist")}
                    // style={{ color: "blue", cursor: "pointer", textDecoration: "underline" }}
                  >
                    /checklist
                  </span>
                  &nbsp;
                  <span style={{ color: "inherit" }}>&lt;circular_number&gt;</span>
                </li>
                <li>
                  <strong>Example:</strong>
                  <span
                    className="clickable-link"
                    // onClick={() =>
                    //   handleSendMessage(
                    //     "/checklist DoR.RET.REC.59/12.01.001/2023-24"
                    //   )
                    // }
                  >
                    /checklist DoR.RET.REC.59/12.01.001/2023-24
                  </span>
                </li>
                <li>
                  <strong>Natural Language example:</strong> What are action
                  items mentioned in the circular
                  DoR.RET.REC.59/12.01.001/2023-24
                </li>
              </ul>
            </span>
          </button>

          <button className={`box ${ingestionInProgress ? 'disabled-box' : ''}`}
          disabled={ingestionInProgress || selectedRows.length !== 1}
          onClick={() => {
            setIsPromptMode(true);
            setSelectedDocuments([]);
            setSelectedRows([]);
            handleSendMessage(`/summary ${selectedRows[0].circularNumber}`);
          }}>

            <img
              src="/circular-icon.png"
              alt="Question Icon"
              className="icon"
            />
            <h4>Summary</h4>
            <img src="/info.png" alt="Info Icon" className="info-icon" />
            <span className="header-tooltip">
              <ul>
                <li>
                  <strong>Description:</strong> Get the important information
                  about a circular, an AI generated summary along with three
                  buttons to access the references, changes and actions related
                  to that circular.
                </li>
                <li>
                  {/* <strong>Syntax:</strong> /circular &lt;circular_number&gt; */}
                  <strong>Syntax:</strong>{" "}
                  <span
                    className="clickable-link"
                    // onClick={() => setInputText("/circular")}
                    // style={{ color: "blue", cursor: "pointer", textDecoration: "underline" }}
                  >
                    /summary
                  </span>
                  &nbsp;
                  <span style={{ color: "inherit" }}>&lt;circular_number&gt;</span>
                </li>
                <li>
                  <strong>Example:</strong>
                  <span
                    className="clickable-link"
                    // onClick={() =>
                    //   handleSendMessage(
                    //     "/circular DoR.REG/LIC.No.72/16.05.000/2023-24"
                    //   )
                    // }
                  >
                    /summary DoR.REG/LIC.No.72/16.05.000/2023-24
                  </span>
                </li>
                <li>
                  <strong>Natural Language example:</strong> Natural language
                  support for this command is still under development
                </li>
              </ul>
            </span>
          </button>
          <button
            className={`box ${ingestionInProgress ? 'disabled-box' : ''}`}
            disabled={ingestionInProgress || selectedRows.length !== 2}
            onClick={() => {
              setIsPromptMode(true);
              setSelectedDocuments([]);
              setSelectedRows([]);
              setUserMessage("/comparedoc")
              const [file1, file2] = selectedRows.map(r => r.id);
                handleCompareDocuments1(file1, file2);
            }}
          >
            <img src="/circular-icon.png" alt="Question Icon" className="icon" />
            <h4>Compare Doc</h4>
            <img src="/info.png" alt="Info Icon" className="info-icon" />
            <span className="header-tooltip-compare">
              <ul>
                <li><strong>Description:</strong>comparison between 2 documents</li>
                <li>
                  <strong>Syntax:</strong> <span className="clickable-link">/comparedoc</span>
                </li>
                <li>
                  <strong>Example:</strong> <span className="clickable-link">/comparedoc</span>
                </li>
                <li>
                  <strong>Natural Language example:</strong> Natural language support for this command is still under development
                </li>
              </ul>
            </span>
          </button>

        </div>
      </div>
    );
  };
  const handleBackToMenu = () => {
    setMessages([]);
    setChatPlaceholder(placeholderText());
  };

  const [topicsData, setTopicsData] = useState({});

  const handleChatContainerError = () => {
    setErrorMessage("Complieaze is down. Please contact the team.");
    setIsErrorModalOpen(true);
  };

  useEffect(() => {
    if (selectedRegulator) {
      setAvailableTopics(topicsByRegulator[selectedRegulator]);
      setSelectedTopics([]);
    }
  }, [selectedRegulator]);


  const debouncedUpdateSelection = useCallback(
    debounce((updatedSelected) => {
      setSelectedRegulator(updatedSelected);
    }, 300),
  )


  const handleRegulatorChange = (regulator) => {
    const updatedSelected = selectedRegulator.includes(regulator)
      ? selectedRegulator.filter((item) => item !== regulator)
      : [...selectedRegulator, regulator];

    debouncedUpdateSelection(updatedSelected);
  };

  const handleSelectAllChange = useCallback(() => {
    if (isSelectAll) {
      debouncedUpdateSelection([]); 
    } else {
      debouncedUpdateSelection(regulators); 
    }
    setIsSelectAll(!isSelectAll);
  }, [isSelectAll, regulators, debouncedUpdateSelection]);

  useEffect(() => {
    setIsSelectAll(selectedRegulator.length === regulators.length);
  }, [selectedRegulator, regulators]);


  const fetchTopics = async () => {
    try {
      const payloadRegulators = selectedRegulator.map((regulator) => regulator);
      const response = await axios.post(config.GET_TOPIC, {
        regulators: payloadRegulators,
        is_regulator_change:true
      });
    } catch (error) {
      console.error("Error fetching topics data:", error);
    }
  };

  const RegulatorfetchTopics = async (currentRegulators) => {
    try {
      const payloadRegulators = currentRegulators.map((regulator) => regulator);
      const response = await axios.post(config.GET_TOPIC, {
        regulators: payloadRegulators,
      });
      console.log("Payload sent to API:", payloadRegulators);
    } catch (error) {
      console.error("Error fetching topics data:", error);
    }
  };

  const fetchRegulator = async () => {
    try {
      const response = await axios.get(config.GET_REGULATOR_API);
      const data = response.data;
      setRegulator(data.regulator);
      setMetadata(data.metadata);
      if (!fileUploadVisible) {
      setQAContext(`${data.regulator} all documents`);
      }
      await fetchQuestions();
    } catch (error) {
      console.error("Error fetching regulator:", error);
    }
  };

  const RegulatorfetchRegulator = async () => {
    try {
      const response = await axios.get(config.GET_REGULATOR_API);
      const data = response.data;
      setRegulator(data.regulator);
      setMetadata(data.metadata);
      // setQAContext(`${data.regulator} all documents`);
    } catch (error) {
      console.error("Error fetching regulator:", error);
    }
  };


    const fetchPublicRegulators = async () => {
      try {
        const response = await axios.get(config.GET_PUBLIC_REGULATOR);
        setpublicRegulatorList(response.data);
      } catch (error) {
        console.error("Error fetching regulator list", error);
      }
    };

  const handleSubmit = async () => {
    setCurrentPage(0);
    setFormLoading(true);
    try {
      await fetchTopics();
      await fetchRegulator();
      await  fetchPublicRegulators();
    } catch (error) {
      console.error("Error during form submission:", error);
    } finally {
      setFormLoading(false);
      handleBrowseSubmit();
      setShowRegulatorForm(false);
    }
  };

  const handleCloseForm = () => {
    setShowRegulatorForm(false);
  };
 
  const fetchRegulators = async () => {
    try {
      const response = await fetch(config.SELECT_REGULATOR_ACCESS);
      const data = await response.json();
      const regulatorList = data.regulators.map(regulator => regulator); 
      setRegulators(regulatorList);
      console.log(selectedRegulator)
    } catch (error) {
      console.error("Error fetching regulators:", error);
    }
  };

  useEffect(() => {
    fetchRegulators();
  }, []);
  
 
  useEffect(() => {
    {config.SAAS_DEPLOYMENT && (
      fetchDomains()
    )
  }
  }, [chatMode]);


  const fetchDomains = async () => {
    try {
      const response = await fetch(config.SELECT_DOMAIN_ACCESS);
      const data = await response.json();
  
      // Use the correct key "domain"
      const domainList = data.domain.map((domain) => domain);
      setDomains(domainList);
    } catch (error) {
      console.error("Error fetching domains:", error);
    }
  };
  
  
  
  const handleToggleForm = () => {
    setShowRegulatorForm((prev) => !prev);
    if (!showRegulatorForm) {
      // fetchRegulators();
    }
  };

  const handleTopicChange = (event) => {
    const { value } = event.target;
    const updatedTopics = typeof value === "string" ? value.split(",") : value;
    setSelectedTopics(updatedTopics);
    setTopicsByRegulator((prevState) => ({
      ...prevState,
      [selectedRegulator]: updatedTopics,
    }));
  };

  const renderSelectedValue = (selected) => {
    if (selected.length > 2) {
      return (
        <div className="selected-topics">
          {selected.slice(0, 2).map((value) => (
            <Chip key={value} label={value} style={{ margin: 2 }} />
          ))}
          <span>...</span>
        </div>
      );
    }
    return selected.map((value) => (
      <Chip key={value} label={value} style={{ margin: 2 }} />
    ));
  };

  const closeModal = () => {
    setIsErrorModalOpen(false);
  };

  const [chatPlaceholder, setChatPlaceholder] = useState(placeholderText());

  useEffect(() => {
    let interval;
    if (isRecording) {
      interval = setInterval(() => {
        setDotSequence((dotSequence) => (dotSequence + 1) % 3);
      }, 500);
    } else {
      setDotSequence(0);
    }
    return () => clearInterval(interval);
  }, [isRecording]);

  const toggleUserProfileDropdown = () => {
    setIsUserProfileDropdownOpen(!isUserProfileDropdownOpen);
  };

  const toggleMobileMenu = () => {
    setMobileMenuOpen(!isMobileMenuOpen);
  };

  const circularsuggetions = [
    "RBI/2023/01",
    "RBI/2023/02",
    "RBI/2023/03",
    "SEBI/2023/01",
    "SEBI/2023/02",
    "SEBI/2023/03",
    "Reorganisation of Districts in the State of Rajasthan – Review of Lead Bank Responsibility",
  ];

  const sonarsuggestions = [
    {
      command: "/sonarq search_after_date_filter: None",
      hint: "(add date in format of dd/mm/yyyy)"
    },
    {
      command: "/sonarq search_before_date_filter: None",
      hint: "(add date in format of dd/mm/yyyy)"
    },
    {
      command: "/sonarq search_context_size: high",
      hint: ""
    }
  ];
  

  const allSuggestions = [
    // "/question How often should IRRBB policies be reviewed?",
    // "/question What is the limit for offline payment transactions as of 2024?",
    // "/question What is KYC?",
    // "/question What is AML?",
    // "/question What are the safeguards that banks should take for preventing misuse of lost/stolen cards?",
    // "/question List the steps that banks with foreign branches should do to translate their financial statements",
    // "/question What should banks do to obtain consent for sharing customer information?",
    // "/question What should banks do to ensure that the consumer knows about the calculation of finance charges?",
    // "/question What should banks do before reporting the default status of a credit card holder to CIBIL?",
    // "/question What should banks do so that the identity of the person withdrawing cash from the ATM can be established?",
    // "/question How should the request for closure of credit card be treated by the bank ?",
    "/circular DoR.REG/LIC.No.72/16.05.000/2023-24",
    "/changes A.P. (DIR Series) Circular No. 13",
    "/checklist Master Direction on Information Technology Governance, Risk, Controls and Assurance Practices",
    "/checklist Master Circular – Housing Finance",
    "/references DoR.RET.REC.59/12.01.001/2023-24",
    "/browse",
    "/question",
    "How often should IRRBB policies be reviewed?",
    "What is the limit for offline payment transactions as of 2024?",
    "What is KYC?",
    "What is AML?",
    "What are the safeguards that banks should take for preventing misuse of lost/stolen cards?",
    "List the steps that banks with foreign branches should do to translate their financial statements",
    "What should banks do to obtain consent for sharing customer information?",
    "What should banks do to ensure that the consumer knows about the calculation of finance charges?",
    "What should banks do before reporting the default status of a credit card holder to CIBIL?",
    "What should banks do so that the identity of the person withdrawing cash from the ATM can be established?",
    "How should the request for closure of credit card be treated by the bank ?",
    "List all the circulars from last year.",
    "/help",
    ...circularsuggetions,
    ...sonarsuggestions.map((s) => `${s.command} ${s.hint}`.trim()),
    ...questionSuggestions
    // '/info',
  ];

  const rbiSuggestions = [
    // "/question How often should IRRBB policies be reviewed?",
    // "/question What is the limit for offline payment transactions as of 2024?",
    // "/question What is KYC?",
    // "/question What is AML?",
    // "/question What are the safeguards that banks should take for preventing misuse of lost/stolen cards?",
    // "/question List the steps that banks with foreign branches should do to translate their financial statements",
    // "/question What should banks do to obtain consent for sharing customer information?",
    // "/question What should banks do to ensure that the consumer knows about the calculation of finance charges?",
    // "/question What should banks do before reporting the default status of a credit card holder to CIBIL?",
    // "/question What should banks do so that the identity of the person withdrawing cash from the ATM can be established?",
    // "/question How should the request for closure of credit card be treated by the bank ?",
    "/circular DoR.REG/LIC.No.72/16.05.000/2023-24",
    "/changes A.P. (DIR Series) Circular No. 13",
    "/checklist Master Direction on Information Technology Governance, Risk, Controls and Assurance Practices",
    "/checklist Master Circular – Housing Finance",
    "/references DoR.RET.REC.59/12.01.001/2023-24",
    "/browse",
    "/question",
    "How often should IRRBB policies be reviewed?",
    "What is the limit for offline payment transactions as of 2024?",
    "What is KYC?",
    "What is AML?",
    "What are the safeguards that banks should take for preventing misuse of lost/stolen cards?",
    "List the steps that banks with foreign branches should do to translate their financial statements",
    "What should banks do to obtain consent for sharing customer information?",
    "What should banks do to ensure that the consumer knows about the calculation of finance charges?",
    "What should banks do before reporting the default status of a credit card holder to CIBIL?",
    "What should banks do so that the identity of the person withdrawing cash from the ATM can be established?",
    "How should the request for closure of credit card be treated by the bank ?",
    "List all the circulars from last year.",
    "/help",
    // '/info',
    "List all the circulars from last year.",
    ...sonarsuggestions.map((s) => `${s.command} ${s.hint}`.trim()),
    ...questionSuggestions
  ];

  const sebiSuggestions = [
    // "/question What is the new requirement for fund managers of commodity-based funds like Gold ETFs and Silver ETFs?",
    // "/question What principle must stock exchanges follow when monitoring clients funds with stock brokers?",
    // "/question What change has SEBI made regarding the fit and proper text on contract notes?",
    // "/question When is the new effective date for top 100 listed entities to verify market rumours?",
    // "/question What is a Zero Coupon Zero Principal Instrument?",
    // "/question How long is the validity of the accreditation certificate if an applicant meets the eligibility criteria for each of the preceding two financial years?",
    // '/question What is the purpose of the "Aggregate Escrow Demat Account"?',
    "/circular SEBI/HO/DDHS/DDHS-PoD-2/P/CIR/2024/108",
    "/references SEBI/HO/DDHS/DDHS-PoD-2/P/CIR/2024/115",
    "/changes SEBI/HO/DDHS/DDHS-PoD-2/P/CIR/2024/108",
    "/checklist Master Circular for Alternative Investment Funds (AIFs)",
    "/checklist Master Circular for Mutual Funds",
    "/browse",
    "/question",
    "What is the new requirement for fund managers of commodity-based funds like Gold ETFs and Silver ETFs?",
    "What principle must stock exchanges follow when monitoring clients funds with stock brokers?",
    "What change has SEBI made regarding the fit and proper text on contract notes?",
    "When is the new effective date for top 100 listed entities to verify market rumours?",
    "What is a Zero Coupon Zero Principal Instrument?",
    "How long is the validity of the accreditation certificate if an applicant meets the eligibility criteria for each of the preceding two financial years?",
    'What is the purpose of the "Aggregate Escrow Demat Account"?',
    "List all the circulars from last year.",
    "/help",
    ...sonarsuggestions.map((s) => `${s.command} ${s.hint}`.trim()),
    ...questionSuggestions
    // '/info',
  ];
 

  const [filteredSuggestions, setFilteredSuggestions] = useState(allSuggestions);
  useEffect(() => {
    if (regulator === "RBI") {
      setFilteredSuggestions(rbiSuggestions);
    } else if (regulator === "SEBI") {
      setFilteredSuggestions(sebiSuggestions);
    } else if (regulator === "RBI,SEBI" || regulator === "SEBI,RBI") {
      setFilteredSuggestions([...rbiSuggestions, ...sebiSuggestions]);
    } else {
      setFilteredSuggestions(allSuggestions);
    }
  }, [regulator]);
  
  // const handleInputChange = async (event) => {
  //   let newText = event.target.value;
  //   setInputText(newText);

  //   let filtered = [];
  
  //   const lowerText = newText.toLowerCase().trim();
  
  //   if (lowerText.startsWith("/summary") && circularSuggestions.length > 0) {
  //     const keyword = lowerText.replace("/summary", "").trim();
  
  //     const fuse = new Fuse(
  //       circularSuggestions.map(text => ({ text })),
  //       {
  //         keys: ['text'],
  //         threshold: config.AutosuggestionThreshold,
  //       }
  //     );
  
  //     const results = fuse.search(keyword);
  //     filtered = results.map(res => res.item.text);
  //   }
  
  //   else if (lowerText.startsWith("/question") && questionSuggestions.length > 0) {
  //     const keyword = lowerText.replace("/question", "").trim();
  
  //     const fuse = new Fuse(
  //       questionSuggestions.map(text => ({ text })),
  //       {
  //         keys: ['text'],
  //         threshold: config.AutosuggestionThreshold,
  //       }
  //     );
  
  //     const results = fuse.search(keyword);
  //     filtered = results.map(res => res.item.text);
  //   }
  
  //   else {
  //     filtered = filteredSuggestions.filter((suggestion) =>
  //       suggestion.toLowerCase().includes(lowerText)
  //     );
  //   }
  
  //   setSuggestions(filtered);
  //   setSuggestionsVisible(newText.trim() !== "" && filtered.length > 0);
  //   setChatPlaceholder(placeholderText);
  // };
 
  const fuseAll = useMemo(() => {
    const allSuggestions = [...filteredSuggestions, ...questionSuggestions];
    return new Fuse(allSuggestions.map(t => ({ text: t })), {
      keys: ["text"],
      threshold: config.AutosuggestionThreshold,
    });
  }, [filteredSuggestions, questionSuggestions, config.AutosuggestionThreshold]);
  

  const runSearch = useCallback(
    debounce((text, setFiltered) => {
      const lowerText = text.toLowerCase().trim();
      if (!lowerText) {
        setFiltered([]);
        return;
      }
  
      if (lowerText.startsWith("/summary") && circularSuggestions.length > 0) {
        const keyword = lowerText.replace("/summary", "").trim();
  
        const fuseSummary = new Fuse(
          circularSuggestions.map(t => ({ text: t })),
          { keys: ["text"], threshold: config.AutosuggestionThreshold }
        );
        const results = fuseSummary.search(keyword);
        setFiltered(results.map(r => r.item.text));
      } else {
        const results = fuseAll.search(lowerText);
        setFiltered(results.map(r => r.item.text));
      }
    }, 200),
    [circularSuggestions, fuseAll]
  );
  
  

const handleInputChange = (event) => {
  const newText = event.target.value;
  setInputText(newText);

  runSearch(newText, (filtered) => {
    setSuggestions(filtered);
    setSuggestionsVisible(newText.trim() !== "" && filtered.length > 0);
    setChatPlaceholder(placeholderText());
  });
};

const fetchQuestions = async () => {
  try {
    const response = await fetch('/get_questions');
    if (!response.ok) throw new Error('Network response was not ok');

    const data = await response.json();
    const formatted = data.map(q => `${q.question}`);
    setQuestionSuggestions(formatted);
  } catch (error) {
    console.error('Error fetching questions:', error);
  }
};
  
useEffect(() => {
  // Fetch questions for auto-suggestions on initial load
  fetchQuestions();
}, []);
 
  const handleSpellSuggestionClick = (suggestion) => {
    const words = inputText.split(/\s+/);
    words[words.length - 1] = suggestion; 
    const newText = words.join(" ");
    setInputText(newText);
    setSpellingSuggestions([]);
  };

  const regulatorArray = regulator.split(",").map((reg) => reg.trim().toLowerCase());

  const hasRegulatorInList = !regulatorArray.every((reg) =>
    publicregulatorList.some((pubReg) => pubReg.toLowerCase() === reg)
  );
  const handleSendMessage1 = async (message = null, id = null, isBatchEntry = false, batchDocumentIds = null) => {
    const originalMessage =
        typeof message === "string"
            ? message.trim()
            : String(inputText || "").trim();
    let textToSend = originalMessage;
    controllerRefSend.current = new AbortController();
    const signal = controllerRefSend.current.signal;
    const docId = id;
  
    try {
        const sessionToken = document.cookie.replace(
            /(?:(?:^|.*;\s*)sessionToken\s*=\s*([^;]*).*$)|^.*$/,
            "$1"
        );
  
        if (textToSend.includes("/browse")) {
            textToSend = "/compliance";
        } else if (textToSend.toLowerCase().includes("/checklist")) {
            textToSend = textToSend.replace(/\/checklist/gi, "/action");
        }
  
        setUserMessage(originalMessage);
        if (textToSend.startsWith("/comparedoc")) {
            setFileUploadVisible(true);
            setCompareButtonVisible(true);
            setUserMessage(originalMessage);
            setInputText("");
            setFile1(null);
            setFile1Name("");
            setFile2(null);
            setFile2Name("");
            setMessages((prevMessages) => [
                ...prevMessages,
                { text: originalMessage, isUser: true },
            ]);
            return; 
        }
        setUserMessage(originalMessage);

        if (originalMessage !== "") {
            const userMessage = { text: originalMessage, isUser: true };
            setMessages((prevMessages) => [...prevMessages, userMessage]);
            setLoading(true);
            setInputText("");
            setSuggestionsVisible(false);
  
            // Prepare request body - send batch_id for batch entries, doc_id for regular documents
            const requestBody = { user_input: textToSend };
            if (isBatchEntry) {
                requestBody.batch_id = docId;
                // Also send comma-separated document IDs for batch entries
                if (batchDocumentIds) {
                    requestBody.id = batchDocumentIds;
                }
            } else if (docId) {
                requestBody.doc_id = docId;
            }

            const response = await fetch(config.RESPONSE_API, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRF-Token": sessionToken,
                },
                body: JSON.stringify(requestBody),
                signal,
            });
  
            if (response.ok) {
                const Response_body = await response.json();
                const content = Response_body["content"];
                const content_type = Response_body["content_type"];
                const displayRegulator = regulator === "CUSTOM" ? "INTERNAL GUIDELINES" : regulator;
  
                const chatId = activeChatIndex >= 0 ? chatHistory[activeChatIndex]?.id : null;
                if (chatId) { 
                const historyResponse = await fetch(config.HISTORY_API, {
                    method: "GET",
                });
  
                let chatHistoryMessages = [];
                if (historyResponse.ok) {
                    chatHistoryMessages = await historyResponse.json();
                    const newResponse = {
                      content,
                      content_type,
                      Regulator: displayRegulator,
                      user_question: originalMessage,
                    };
                    setchatApiResponse((prevResponses) => [
                      ...prevResponses,
                      ...chatHistoryMessages,
                      newResponse, 
                  ]);
                } else {
                    console.error("Failed to fetch chat history");
                }
              }else {
                const newResponse = {
                  content,
                  content_type,
                  Regulator: displayRegulator,
                  user_question: originalMessage,
                };
                setchatApiResponse((prevResponses) => [
                  ...prevResponses,
                  newResponse, 
              ]);
              console.error("Invalid chatId received from /get_chatnames_api");
            }
            const Component = UIComponentFactory(content_type);
            setLastMessage({ question: originalMessage, answer: content });
            Component.transform(Response_body);
        } 
        
             else if (response.status === 401) {
                setIsSavingChat(false);
                const errorResponse = await response.json();
  
                if (window.confirm("Session expired. Please log in again. Click Login to continue.")) {
                    setIsSavingChat(true);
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
                    setIsSavingChat(false);
                }
            } else if (response.status === 302) {
                const redirectedUrl = response.headers.get("Location");
            } else if (response.status === 403) {
                toast.error("You don’t have access to this regulator.");
            } else {
                console.error("Error:", response.statusText);
            }
          }
    } catch (error) {
        console.error("Error:", error);
    } finally {
        setLoading(false);
    }
  };
//   const handleSendMessage1 = async (message = null, id = null, isBatchEntry = false, batchDocumentIds = null) => {
//     const originalMessage =
//         typeof message === "string"
//             ? message.trim()
//             : String(inputText || "").trim();
//     let textToSend = originalMessage;
//     controllerRefSend.current = new AbortController();
//     const signal = controllerRefSend.current.signal;
//     const docId = id;
  
//     try {
//         const sessionToken = document.cookie.replace(
//             /(?:(?:^|.*;\s*)sessionToken\s*=\s*([^;]*).*$)|^.*$/,
//             "$1"
//         );
  
//         if (textToSend.includes("/browse")) {
//             textToSend = "/compliance";
//         } else if (textToSend.toLowerCase().includes("/checklist")) {
//             textToSend = textToSend.replace(/\/checklist/gi, "/action");
//         }
  
//         setUserMessage(originalMessage);
//         if (textToSend.startsWith("/comparedoc")) {
//             setFileUploadVisible(true);
//             setCompareButtonVisible(true);
//             setUserMessage(originalMessage);
//             setInputText("");
//             setFile1(null);
//             setFile1Name("");
//             setFile2(null);
//             setFile2Name("");
//             setMessages((prevMessages) => [
//                 ...prevMessages,
//                 { text: originalMessage, isUser: true },
//             ]);
//             return; 
//         }
//         setUserMessage(originalMessage);

//         if (originalMessage !== "") {
//             const userMessage = { text: originalMessage, isUser: true };
//             setMessages((prevMessages) => [...prevMessages, userMessage]);
//             setLoading(true);
//             setInputText("");
//             setSuggestionsVisible(false);
  
//             // Prepare request body - send batch_id for batch entries, doc_id for regular documents
//             const requestBody = { user_input: textToSend };
//             if (isBatchEntry) {
//                 requestBody.batch_id = docId;
//                 // Also send comma-separated document IDs for batch entries
//                 if (batchDocumentIds) {
//                     requestBody.id = batchDocumentIds;
//                 }
//             } else if (docId) {
//                 requestBody.doc_id = docId;
//             }

//             // Make API call but don't use its response
//             const response = await fetch(config.RESPONSE_API, {
//                 method: "POST",
//                 headers: {
//                     "Content-Type": "application/json",
//                     "X-CSRF-Token": sessionToken,
//                 },
//                 body: JSON.stringify(requestBody),
//                 signal,
//             });
  
//             if (response.ok) {
//                 // Ignore the actual API response and use hardcoded response
//                 const Response_body = {
//                     "content": {
//                         "checklist_date": "28-01-2026 17:09:46",
//                         "document_id": "cc195a67f3e8e05d81e1c0fcddeba79c21f5716e99c0bcd84991bc6cd880ffb0",
//                         "pdf_path": "http://localhost:5000/pdf/cc195a67f3e8e05d81e1c0fcddeba79c21f5716e99c0bcd84991bc6cd880ffb0",
//                         "rcm": {
//                             "analysis_method": "Unified_Extraction_With_Risk_And_Process_Description",
//                             "document_type": "SOP",
//                             "is_batch": false,
//                             "processes": [
//                                 {
//                                     "action_item": "Verify that the Business team has a documented process to follow up and ensure timely filing of CHG 1 for security perfection. Check whether there are defined timelines and escalation mechanisms in place to address delays in filing CHG 1.",
//                                     "additional_da_identification": [
//                                         "No additional DA steps mentioned."
//                                     ],
//                                     "applications_used": "NA",
//                                     "checklist": [
//                                         {
//                                             "action_item": "Verify that the Business team has a documented process to follow up and ensure timely filing of CHG 1 for security perfection. Check whether there are defined timelines and escalation mechanisms in place to address delays in filing CHG 1.",
//                                             "short_title": "Review CHG 1 filing process and timeliness",
//                                             "steps": [
//                                                 "Review the documented process maintained by the Business team for following up on CHG 1 filing, including defined timelines and escalation mechanisms.",
//                                                 "Verify records of follow-ups conducted by the Business team to confirm adherence to the documented timelines for CHG 1 filing.",
//                                                 "Check escalation logs or communications to ensure that delays in CHG 1 filing were appropriately escalated and addressed."
//                                             ]
//                                         },
//                                         {
//                                             "action_item": "Review whether the CHG 1 document is consistently signed by the Company Secretary (CS) for ABFL before enabling the client to file the charge. Confirm that there are controls in place to track and document this step in the process.",
//                                             "short_title": "Verify Company Secretary's role in CHG 1 process",
//                                             "steps": [
//                                                 "Review a sample of CHG 1 documents to confirm that they are consistently signed by the Company Secretary (CS) for ABFL before client filing.",
//                                                 "Verify the existence of a tracking mechanism or log that documents the signing of CHG 1 by the CS.",
//                                                 "Check for evidence of periodic reviews or audits conducted to ensure compliance with the requirement of CS sign-off on CHG 1 documents."
//                                             ]
//                                         },
//                                         {
//                                             "action_item": "Evaluate the impact of delays in filing CHG 1 on security creation and potential legal exposure. Review whether the organization has implemented measures to mitigate risks associated with incomplete security creation due to filing delays.",
//                                             "short_title": "Assess risk of delays in CHG 1 filing",
//                                             "steps": [
//                                                 "Review instances of delays in CHG 1 filing and assess their impact on security creation and legal exposure by analyzing related case records.",
//                                                 "Verify the implementation of risk mitigation measures, such as follow-up mechanisms or contingency plans, to address delays in CHG 1 filing.",
//                                                 "Check for documentation of risk assessments or reports prepared by the organization to evaluate the impact of incomplete security creation due to filing delays."
//                                             ]
//                                         }
//                                     ],
//                                     "control_description": "The Business team follows up to ensure timely filing of CHG 1 for security perfection, and the document is signed by the Company Secretary (CS) for ABFL to enable the client to file the charge. This process leads to timely and complete security creation.",
//                                     "control_design_score": 3,
//                                     "control_effective_date": "NA",
//                                     "control_effectiveness_score": 4,
//                                     "control_nature": "Preventive",
//                                     "control_owner": "Business Team / Company Secretary (CS)",
//                                     "control_risk_percentage": "48.00%",
//                                     "control_risk_rating": "Improvement Needed",
//                                     "control_risk_score": "12.00",
//                                     "control_type": "Manual",
//                                     "control_weightage": 1.0,
//                                     "da_performed": "No",
//                                     "da_scenario": "Not applicable – manual validation required.",
//                                     "financial_statement_assertions": [
//                                         "Completeness",
//                                         "Rights & Obligations"
//                                     ],
//                                     "frequency": "Ongoing",
//                                     "impact_of_occurrence_score": 3,
//                                     "inherent_risk_rating": "High Risk",
//                                     "inherent_risk_score": 9,
//                                     "likelihood_of_occurrence_score": 3,
//                                     "process_description": "Follow up with the Business team for perfection of charge for security by filing the CHG 1 on time. Post completion of the CHG 1, obtain the document signed by the Company Secretary (CS) for ABFL to enable the client to file the charge.",
//                                     "process_name": "Collateral Management",
//                                     "residual_risk_rating": "Medium",
//                                     "residual_risk_score": "4.68",
//                                     "risk_description": "Delay in filing CHG 1 may result in incomplete security creation and legal exposure.",
//                                     "risk_type": "Regulatory",
//                                     "sample_size": 40,
//                                     "short_title": "Review CHG 1 filing process and timeliness",
//                                     "source_of_da": "NA",
//                                     "source_page": 1,
//                                     "steps": [
//                                         "Review the documented process maintained by the Business team for following up on CHG 1 filing, including defined timelines and escalation mechanisms.",
//                                         "Verify records of follow-ups conducted by the Business team to confirm adherence to the documented timelines for CHG 1 filing.",
//                                         "Check escalation logs or communications to ensure that delays in CHG 1 filing were appropriately escalated and addressed."
//                                     ],
//                                     "subprocess_name": "Charge Perfection",
//                                     "tod": "Pass"
//                                 },
//                                 {
//                                     "action_item": "Verify that the process for obtaining and issuing NoCs is clearly documented, includes defined roles for the Business and Credit teams, and ensures timely issuance to avoid delays in client transactions. Check for any delays in past NoC issuances and assess their impact on client transactions and organizational reputation.",
//                                     "additional_da_identification": [
//                                         "1. Analyze timestamps of NoC requests and issuance dates to identify delays.",
//                                         "2. Validate completeness of NoC issuance records by cross-checking against client transaction records.",
//                                         "3. Identify exceptions or gaps in collateral charge validation by reviewing audit logs or exception reports.",
//                                         "4. Compare email or meeting records to confirm adherence to coordination protocols during NoC issuance."
//                                     ],
//                                     "applications_used": "NA",
//                                     "checklist": [
//                                         {
//                                             "action_item": "Verify that the process for obtaining and issuing NoCs is clearly documented, includes defined roles for the Business and Credit teams, and ensures timely issuance to avoid delays in client transactions. Check for any delays in past NoC issuances and assess their impact on client transactions and organizational reputation.",
//                                             "short_title": "Review NoC issuance process and timeliness",
//                                             "steps": [
//                                                 "Review the documented NoC issuance process to confirm it includes defined roles for the Business and Credit teams, as well as timelines for issuance.",
//                                                 "Verify a sample of past NoC issuance records to identify any delays, and cross-check the timestamps of requests and issuance dates.",
//                                                 "Assess the impact of identified delays by reviewing client transaction records and any related complaints or reputational risks documented."
//                                             ]
//                                         },
//                                         {
//                                             "action_item": "Review the coordination mechanisms between the Business and Credit teams for obtaining NoCs, including communication protocols and escalation procedures in case of delays or disputes. Ensure that responsibilities are clearly assigned and followed.",
//                                             "short_title": "Check coordination between Business and Credit teams",
//                                             "steps": [
//                                                 "Review communication protocols and escalation procedures documented for coordination between the Business and Credit teams.",
//                                                 "Verify a sample of email or meeting records to confirm adherence to the defined coordination mechanisms during NoC issuance.",
//                                                 "Check the assignment of responsibilities by reviewing RACI matrices or other responsibility assignment documents."
//                                             ]
//                                         },
//                                         {
//                                             "action_item": "Verify that controls are in place to ensure NoCs are issued only after proper validation of collateral charges by other Banks/FIIs. Check for any gaps in the validation process that could lead to errors or reputational risks.",
//                                             "short_title": "Assess controls for collateral charge creation",
//                                             "steps": [
//                                                 "Review the documented process for validating collateral charges by other Banks/FIIs before issuing NoCs.",
//                                                 "Verify a sample of NoC issuance records to confirm that validation of collateral charges was completed and documented prior to issuance.",
//                                                 "Check for any gaps in the validation process by reviewing exception reports or audit logs for errors or missed validations."
//                                             ]
//                                         }
//                                     ],
//                                     "control_description": "The Business team, along with Credit, follows up to obtain the NoC in case of collateral creation where other Banks/FIIs have a charge, and issues the NoC to the client for creating a charge on collaterals pledged in favor of ABFL. This process leads to timely NoC issuance and smooth client transactions.",
//                                     "control_design_score": 3,
//                                     "control_effective_date": "NA",
//                                     "control_effectiveness_score": 4,
//                                     "control_nature": "Preventive",
//                                     "control_owner": "Business Team / Credit Team",
//                                     "control_risk_percentage": "48.00%",
//                                     "control_risk_rating": "Improvement Needed",
//                                     "control_risk_score": "12.00",
//                                     "control_type": "Manual",
//                                     "control_weightage": 1.0,
//                                     "da_performed": "Yes",
//                                     "da_scenario": "Data analytics to be performed to verify NoC issuance timelines by comparing timestamps of requests and issuance dates.",
//                                     "financial_statement_assertions": [
//                                         "Completeness",
//                                         "Rights & Obligations"
//                                     ],
//                                     "frequency": "Ongoing",
//                                     "impact_of_occurrence_score": 3,
//                                     "inherent_risk_rating": "High Risk",
//                                     "inherent_risk_score": 9,
//                                     "likelihood_of_occurrence_score": 3,
//                                     "process_description": "Follow up with the Business team along with Credit for obtaining the NoC in case of creation of the collateral on which other Banks/FIIs have a charge. Issue NoC to the client for creation of charge on the collaterals pledged in favor of ABFL, to be created for other Banks/FIIs.",
//                                     "process_name": "Collateral Management",
//                                     "residual_risk_rating": "Medium",
//                                     "residual_risk_score": "4.68",
//                                     "risk_description": "Failure to issue NoC for collateral charge creation may delay client transactions and lead to reputational damage.",
//                                     "risk_type": "Reputational",
//                                     "sample_size": 40,
//                                     "short_title": "Review NoC issuance process and timeliness",
//                                     "source_of_da": "NoC issuance records, client transaction records, audit logs, exception reports, email or meeting records",
//                                     "source_page": 1,
//                                     "steps": [
//                                         "Review the documented NoC issuance process to confirm it includes defined roles for the Business and Credit teams, as well as timelines for issuance.",
//                                         "Verify a sample of past NoC issuance records to identify any delays, and cross-check the timestamps of requests and issuance dates.",
//                                         "Assess the impact of identified delays by reviewing client transaction records and any related complaints or reputational risks documented."
//                                     ],
//                                     "subprocess_name": "No Objection Certificate (NoC) Issuance",
//                                     "tod": "Pass"
//                                 },
//                                 {
//                                     "action_item": "Verify that the Accounts team confirms no outstanding compliances from the client during foreclosure, including statutory obligations such as TDS certificates, and that this confirmation is documented appropriately.",
//                                     "additional_da_identification": [
//                                         "1. Validate that all statutory obligations listed in the client's compliance checklist are accounted for in the system entries.",
//                                         "2. Compare system entries against supporting documents such as TDS certificates, NoC, or other compliance-related records to ensure accuracy.",
//                                         "3. Identify any missing or inconsistent entries in the system related to statutory obligations during foreclosure.",
//                                         "4. Analyze the completeness of the compliance records maintained by the Accounts team against the system entries."
//                                     ],
//                                     "applications_used": "NA",
//                                     "checklist": [
//                                         {
//                                             "action_item": "Verify that the Accounts team confirms no outstanding compliances from the client during foreclosure, including statutory obligations such as TDS certificates, and that this confirmation is documented appropriately.",
//                                             "short_title": "Review compliance confirmation during foreclosure",
//                                             "steps": [
//                                                 "Obtain and review the documented confirmation from the Accounts team indicating that no outstanding compliances, including statutory obligations such as TDS certificates, are pending from the client during foreclosure.",
//                                                 "Verify the completeness of the confirmation by cross-checking it against the client's compliance records and statutory obligation logs maintained by the Accounts team.",
//                                                 "Check whether the confirmation has been appropriately documented and approved by the designated authority as per the defined process."
//                                             ]
//                                         },
//                                         {
//                                             "action_item": "Review the system to ensure that appropriate entries are made to reflect the resolution of all statutory obligations during foreclosure, and verify the accuracy and completeness of these entries.",
//                                             "short_title": "Check system entries for compliance resolution",
//                                             "steps": [
//                                                 "Access the system used for foreclosure management and retrieve the entries made to reflect the resolution of statutory obligations during foreclosure.",
//                                                 "Verify the accuracy of the entries by cross-referencing them with supporting documents such as TDS certificates, NoC, or other compliance-related records.",
//                                                 "Check the completeness of the entries by ensuring all statutory obligations listed in the client's compliance checklist are accounted for in the system."
//                                             ]
//                                         },
//                                         {
//                                             "action_item": "Evaluate the process for identifying and mitigating risks associated with unresolved statutory obligations during foreclosure, including the adequacy of controls in place to prevent such occurrences.",
//                                             "short_title": "Assess risk of unresolved obligations",
//                                             "steps": [
//                                                 "Review the documented process for identifying and mitigating risks associated with unresolved statutory obligations during foreclosure, including any red-flag mechanisms.",
//                                                 "Verify the adequacy of controls by examining whether unresolved obligations are escalated to the appropriate authorities and addressed in a timely manner.",
//                                                 "Check whether there is evidence of periodic reviews or audits conducted to assess the effectiveness of the controls in preventing unresolved obligations."
//                                             ]
//                                         }
//                                     ],
//                                     "control_description": "The Accounts team confirms that no compliances are due from the client during foreclosure, including statutory obligations like TDS certificates, and appropriate entries are made in the system. Such checks ensure all statutory obligations are resolved during foreclosure.",
//                                     "control_design_score": 5,
//                                     "control_effective_date": "NA",
//                                     "control_effectiveness_score": 5,
//                                     "control_nature": "Preventive",
//                                     "control_owner": "Accounts Team",
//                                     "control_risk_percentage": "100%",
//                                     "control_risk_rating": "Robust",
//                                     "control_risk_score": "25.00",
//                                     "control_type": "Manual",
//                                     "control_weightage": 1.0,
//                                     "da_performed": "Yes",
//                                     "da_scenario": "Data analytics to be performed to verify the completeness and accuracy of system entries reflecting the resolution of statutory obligations during foreclosure by cross-referencing with supporting compliance records.",
//                                     "financial_statement_assertions": [
//                                         "Completeness",
//                                         "Accuracy"
//                                     ],
//                                     "frequency": "Ongoing",
//                                     "impact_of_occurrence_score": 3,
//                                     "inherent_risk_rating": "High Risk",
//                                     "inherent_risk_score": 9,
//                                     "likelihood_of_occurrence_score": 3,
//                                     "process_description": "In case of foreclosure, confirmation is obtained from the Accounts team to ensure that no compliances are due from the client. This includes verifying statutory obligations such as TDS certificates. Appropriate entries are then made in the system to reflect the resolution of these obligations.",
//                                     "process_name": "Prepayment and Foreclosure Management",
//                                     "residual_risk_rating": "Low",
//                                     "residual_risk_score": "0.00",
//                                     "risk_description": "Failure to confirm compliance during foreclosure may result in unresolved statutory obligations.",
//                                     "risk_type": "Regulatory",
//                                     "sample_size": 40,
//                                     "short_title": "Review compliance confirmation during foreclosure",
//                                     "source_of_da": "Foreclosure management system, client compliance records, statutory obligation logs",
//                                     "source_page": 1,
//                                     "steps": [
//                                         "Obtain and review the documented confirmation from the Accounts team indicating that no outstanding compliances, including statutory obligations such as TDS certificates, are pending from the client during foreclosure.",
//                                         "Verify the completeness of the confirmation by cross-checking it against the client's compliance records and statutory obligation logs maintained by the Accounts team.",
//                                         "Check whether the confirmation has been appropriately documented and approved by the designated authority as per the defined process."
//                                     ],
//                                     "subprocess_name": "Foreclosure Compliance",
//                                     "tod": "Pass"
//                                 },
//                                 {
//                                     "action_item": "Verify that the process for timely collection of prepayment charges is clearly defined, consistently followed, and documented. Check whether applicable prepayment charges are being collected without delays and assess the adequacy of controls in place to prevent financial loss due to uncollected charges.",
//                                     "additional_da_identification": [
//                                         "1. Analyze payment records to confirm prepayment charges were collected within defined timelines.",
//                                         "2. Identify transactions with delayed or missing prepayment charges by comparing payment dates against defined timelines.",
//                                         "3. Validate completeness of prepayment charge collection by reconciling system entries with payment records.",
//                                         "4. Query waiver cases to confirm approvals were obtained from the Business Head or National Sales Head as per policy.",
//                                         "5. Identify any deviations in the approval process for waivers by analyzing audit trails or monitoring mechanisms.",
//                                         "6. Validate instances of uncollected charges to assess whether implemented controls effectively mitigated financial loss."
//                                     ],
//                                     "applications_used": "NA",
//                                     "checklist": [
//                                         {
//                                             "action_item": "Verify that the process for timely collection of prepayment charges is clearly defined, consistently followed, and documented. Check whether applicable prepayment charges are being collected without delays and assess the adequacy of controls in place to prevent financial loss due to uncollected charges.",
//                                             "short_title": "Review prepayment charge collection process",
//                                             "steps": [
//                                                 "Review the documented process for prepayment charge collection to confirm it is clearly defined, including timelines and responsibilities.",
//                                                 "Verify a sample of prepayment transactions to check if applicable charges were collected within the defined timelines by reviewing payment records and system entries.",
//                                                 "Check for evidence of follow-ups or escalations in cases where prepayment charges were delayed or not collected, and assess the adequacy of controls in place to address such instances."
//                                             ]
//                                         },
//                                         {
//                                             "action_item": "Review the approval process for waiving prepayment penalties or fees. Confirm that all waivers are supported by documented approvals from the Business Head or National Sales Head and assess whether the approval process is consistently followed and adequately monitored.",
//                                             "short_title": "Verify approval process for waivers",
//                                             "steps": [
//                                                 "Review the documented policy or guidelines for waiving prepayment penalties or fees, including the requirement for approvals from the Business Head or National Sales Head.",
//                                                 "Verify a sample of waiver cases by reviewing supporting documentation to confirm that approvals were obtained as per the defined process.",
//                                                 "Check for monitoring mechanisms or audit trails to confirm that the approval process for waivers is consistently followed and deviations, if any, are identified and addressed."
//                                             ]
//                                         },
//                                         {
//                                             "action_item": "Evaluate the effectiveness of safeguards implemented to prevent financial loss due to uncollected prepayment charges. Check for any instances of non-compliance or gaps in the process and recommend improvements if necessary.",
//                                             "short_title": "Assess financial loss prevention controls",
//                                             "steps": [
//                                                 "Review the controls implemented to prevent financial loss due to uncollected prepayment charges, including any system-based or manual checks.",
//                                                 "Verify a sample of transactions to identify any instances of uncollected charges and assess whether the controls in place effectively mitigated the risk of financial loss.",
//                                                 "Check for documented instances of non-compliance or gaps in the process and evaluate whether corrective actions were taken to address these issues."
//                                             ]
//                                         }
//                                     ],
//                                     "control_description": "The Business team ensures timely collection of prepayment charges wherever applicable, and approval from the Business Head or National Sales Head is obtained for waiver of prepayment penalties or fees. This safeguard prevents financial loss due to uncollected prepayment charges.",
//                                     "control_design_score": 4,
//                                     "control_effective_date": "NA",
//                                     "control_effectiveness_score": 4,
//                                     "control_nature": "Preventive",
//                                     "control_owner": "Business Team / Business Head / National Sales Head",
//                                     "control_risk_percentage": "64.00%",
//                                     "control_risk_rating": "Satisfactory",
//                                     "control_risk_score": "16.00",
//                                     "control_type": "Manual",
//                                     "control_weightage": 1.0,
//                                     "da_performed": "Yes",
//                                     "da_scenario": "Data analytics to be performed to verify timely collection of prepayment charges and identify instances of uncollected charges based on payment records and system entries.",
//                                     "financial_statement_assertions": [
//                                         "Completeness",
//                                         "Accuracy"
//                                     ],
//                                     "frequency": "Ongoing",
//                                     "impact_of_occurrence_score": 3,
//                                     "inherent_risk_rating": "High Risk",
//                                     "inherent_risk_score": 9,
//                                     "likelihood_of_occurrence_score": 3,
//                                     "process_description": "In case of prepayments by the clients, ensure timely collection of prepayment charges wherever applicable. Approval from the Business Head or National Sales Head is to be taken for waiver of prepayment penalties or fees.",
//                                     "process_name": "Prepayment and Foreclosure Management",
//                                     "residual_risk_rating": "Low",
//                                     "residual_risk_score": "3.24",
//                                     "risk_description": "Failure to collect prepayment charges may result in financial loss.",
//                                     "risk_type": "Financial",
//                                     "sample_size": 40,
//                                     "short_title": "Review prepayment charge collection process",
//                                     "source_of_da": "Payment records, system entries, audit trails",
//                                     "source_page": 1,
//                                     "steps": [
//                                         "Review the documented process for prepayment charge collection to confirm it is clearly defined, including timelines and responsibilities.",
//                                         "Verify a sample of prepayment transactions to check if applicable charges were collected within the defined timelines by reviewing payment records and system entries.",
//                                         "Check for evidence of follow-ups or escalations in cases where prepayment charges were delayed or not collected, and assess the adequacy of controls in place to address such instances."
//                                     ],
//                                     "subprocess_name": "Prepayment Charge Collection",
//                                     "tod": "Pass"
//                                 },
//                                 {
//                                     "action_item": "Verify that the Relationship team coordinates and follows up effectively to ensure timely closure of all pending post-disbursement compliances. Check if red flags are raised to the appropriate authorities when necessary and assess whether the process ensures regulatory adherence.",
//                                     "additional_da_identification": [
//                                         "1. Analyze compliance tracker data to identify overdue or pending post-disbursement compliances.",
//                                         "2. Validate communication logs or escalation records to confirm red flags raised for overdue or non-compliant cases.",
//                                         "3. Compare CHG 1 filing records against submission timelines to verify timely submission and confirm CS signature.",
//                                         "4. Query coordination records between Business and Credit teams to validate the process for obtaining NoCs for collaterals with existing charges.",
//                                         "5. Verify issuance records of NoCs to clients for creating charges on collaterals pledged in favor of ABFL.",
//                                         "6. Analyze client payment records to confirm collection of prepayment charges and validate approvals for waivers.",
//                                         "7. Validate foreclosure records to ensure all client compliances, including statutory obligations like TDS certificates, have been cleared.",
//                                         "8. Check system entries to confirm updates for prepayments and foreclosures."
//                                     ],
//                                     "applications_used": "NA",
//                                     "checklist": [
//                                         {
//                                             "action_item": "Verify that the Relationship team coordinates and follows up effectively to ensure timely closure of all pending post-disbursement compliances. Check if red flags are raised to the appropriate authorities when necessary and assess whether the process ensures regulatory adherence.",
//                                             "short_title": "Review post-disbursement compliance closure process",
//                                             "steps": [
//                                                 "Review records of pending post-disbursement compliances to identify if follow-ups have been documented by the Relationship team.",
//                                                 "Verify if red flags were raised to the appropriate authorities for overdue or non-compliant cases by checking communication logs or escalation records.",
//                                                 "Check if the closure of pending compliances aligns with regulatory requirements by reviewing the compliance tracker or regulatory adherence reports."
//                                             ]
//                                         },
//                                         {
//                                             "action_item": "Review the process for filing CHG 1 for security charge perfection, including obtaining signatures from the CS for ABFL and ensuring timely filing by the client. Verify coordination between the Business and Credit teams for obtaining NoCs in cases where collaterals have charges from other Banks/FIIs. Check the issuance of NoCs to clients for creating charges on collaterals pledged in favor of ABFL for other Banks/FIIs.",
//                                             "short_title": "Verify charge perfection and collateral management",
//                                             "steps": [
//                                                 "Review the CHG 1 filing records to confirm timely submission and verify if the document has been signed by the CS for ABFL.",
//                                                 "Check coordination records between the Business and Credit teams to confirm the process for obtaining NoCs for collaterals with existing charges from other Banks/FIIs.",
//                                                 "Verify issuance records of NoCs to clients for creating charges on collaterals pledged in favor of ABFL for other Banks/FIIs."
//                                             ]
//                                         },
//                                         {
//                                             "action_item": "Verify the collection of pre-payment charges in cases of client prepayments and review approvals from the Business Head or National Sales Head for waivers of prepayment penalties or fees. For foreclosures, confirm that all client compliances are cleared, including obtaining confirmation from the Accounts team on dues and statutory obligations like TDS certificates, and ensure appropriate system entries are made.",
//                                             "short_title": "Check prepayment and foreclosure compliance",
//                                             "steps": [
//                                                 "Review client payment records to verify the collection of prepayment charges and check for approvals from the Business Head or National Sales Head for any waivers.",
//                                                 "Verify foreclosure records to confirm that all client compliances, including statutory obligations like TDS certificates, have been cleared with confirmation from the Accounts team.",
//                                                 "Check system entries to confirm that appropriate updates have been made for prepayments and foreclosures."
//                                             ]
//                                         }
//                                     ],
//                                     "control_description": "The Relationship team coordinates and follows up to ensure timely closure of all pending post-disbursement compliances, raising red flags to the appropriate authorities when necessary. This process leads to timely compliance closure and regulatory adherence.",
//                                     "control_design_score": 3,
//                                     "control_effective_date": "NA",
//                                     "control_effectiveness_score": 4,
//                                     "control_nature": "Detective",
//                                     "control_owner": "Relationship Team",
//                                     "control_risk_percentage": "48.00%",
//                                     "control_risk_rating": "Improvement Needed",
//                                     "control_risk_score": "12.00",
//                                     "control_type": "Manual",
//                                     "control_weightage": 1.0,
//                                     "da_performed": "Yes",
//                                     "da_scenario": "Data analytics to be performed to verify timely closure of pending post-disbursement compliances and adherence to regulatory requirements using compliance tracker and system entries.",
//                                     "financial_statement_assertions": [
//                                         "Completeness",
//                                         "Disclosure"
//                                     ],
//                                     "frequency": "Ongoing",
//                                     "impact_of_occurrence_score": 3,
//                                     "inherent_risk_rating": "High Risk",
//                                     "inherent_risk_score": 9,
//                                     "likelihood_of_occurrence_score": 3,
//                                     "process_description": "Coordinate and follow up with the Relationship team for timely closure of all pending post-disbursement compliances, raising red flags to the appropriate authorities. Follow up with the Business team for perfection of charge for security by filing the CHG 1 on time and obtaining the same signed by the CS for ABFL to enable the client to file the charge. Follow up with the Business team along with Credit for obtaining the NoC in case of creation of the collateral on which other Banks/FIIs have a charge. Issue NoC to the client for creation of charge on the collaterals pledged in favour of ABFL, to be created for other Banks/FIIs. Ensure timely collection of pre-payment charges in case of prepayments by the clients wherever applicable, and obtain approval from the Business Head or National Sales Head for waiver of prepayment penalties or fees. In case of foreclosure, ensure no compliances are due from the clients by taking confirmation from the Accounts team for the various dues and statutory obligations like TDS certificates from the client and making appropriate entries in the system.",
//                                     "process_name": "Post-Disbursement Compliance Management",
//                                     "residual_risk_rating": "Medium",
//                                     "residual_risk_score": "4.68",
//                                     "risk_description": "Failure to close pending post-disbursement compliances may lead to regulatory non-compliance.",
//                                     "risk_type": "Regulatory",
//                                     "sample_size": 40,
//                                     "short_title": "Review post-disbursement compliance closure process",
//                                     "source_of_da": "Compliance tracker, communication logs, CHG 1 filing records, coordination records, issuance records, client payment records, foreclosure records, system entries",
//                                     "source_page": 1,
//                                     "steps": [
//                                         "Review records of pending post-disbursement compliances to identify if follow-ups have been documented by the Relationship team.",
//                                         "Verify if red flags were raised to the appropriate authorities for overdue or non-compliant cases by checking communication logs or escalation records.",
//                                         "Check if the closure of pending compliances aligns with regulatory requirements by reviewing the compliance tracker or regulatory adherence reports."
//                                     ],
//                                     "subprocess_name": "Pending Compliance Closure",
//                                     "tod": "Pass"
//                                 }
//                             ],
//                             "processing_stats": {
//                                 "average_entries_per_page": 5.0,
//                                 "pages_processed": 0,
//                                 "processing_time_seconds": 47.32629442214966
//                             },
//                             "total_controls": 5,
//                             "total_processes": 5,
//                             "total_risks": 5
//                         },
//                         "title": "ABL Wholesale solution"
//                     },
//                     "content_type": "DzRCMUiComponent"
//                 };
                
//                 const content = Response_body["content"];
//                 const content_type = Response_body["content_type"];
//                 const displayRegulator = regulator === "CUSTOM" ? "INTERNAL GUIDELINES" : regulator;
  
//                 const chatId = activeChatIndex >= 0 ? chatHistory[activeChatIndex]?.id : null;
//                 if (chatId) { 
//                     const historyResponse = await fetch(config.HISTORY_API, {
//                         method: "GET",
//                     });
  
//                     let chatHistoryMessages = [];
//                     if (historyResponse.ok) {
//                         chatHistoryMessages = await historyResponse.json();
//                         const newResponse = {
//                             content,
//                             content_type,
//                             Regulator: displayRegulator,
//                             user_question: originalMessage,
//                         };
//                         setchatApiResponse((prevResponses) => [
//                             ...prevResponses,
//                             ...chatHistoryMessages,
//                             newResponse, 
//                         ]);
//                     } else {
//                         console.error("Failed to fetch chat history");
//                     }
//                 } else {
//                     const newResponse = {
//                         content,
//                         content_type,
//                         Regulator: displayRegulator,
//                         user_question: originalMessage,
//                     };
//                     setchatApiResponse((prevResponses) => [
//                         ...prevResponses,
//                         newResponse, 
//                     ]);
//                     console.error("Invalid chatId received from /get_chatnames_api");
//                 }
                
//                 const Component = UIComponentFactory(content_type);
//                 setLastMessage({ question: originalMessage, answer: content });
//                 Component.transform(Response_body);
//             } else if (response.status === 401) {
//                 setIsSavingChat(false);
//                 const errorResponse = await response.json();
  
//                 if (window.confirm("Session expired. Please log in again. Click Login to continue.")) {
//                     setIsSavingChat(true);
//                     const authTypeResponse = await fetch(config.LOGOUT_API, {
//                         method: "POST",
//                         credentials: "include",
//                     });
//                     if (!authTypeResponse.ok) {
//                         throw new Error("Failed to get authentication type");
//                     }
  
//                     const authTypeData = await authTypeResponse.json();
//                     const authType = authTypeData.authentication_type;
//                     let logoutUrl;
//                     if (authType === "Microsoft") {
//                         logoutUrl = "/microsoft/logout";
//                     } else if (authType === "Google") {
//                         logoutUrl = "/google/logout";
//                     } else {
//                         throw new Error("Unknown authentication type");
//                     }
  
//                     const logoutResponse = await fetch(logoutUrl, {
//                         method: "GET",
//                         credentials: "include",
//                     });
//                     if (logoutResponse.ok) {
//                         window.location.href = "/";
//                     } else {
//                         console.error("Logout failed:", logoutResponse);
//                     }
//                     setIsSavingChat(false);
//                 }
//             } else if (response.status === 302) {
//                 const redirectedUrl = response.headers.get("Location");
//             } else if (response.status === 403) {
//                 toast.error("You don't have access to this regulator.");
//             } else {
//                 console.error("Error:", response.statusText);
//             }
//         }
//     } catch (error) {
//         console.error("Error:", error);
//     } finally {
//         setLoading(false);
//     }
// };
  const handleGenerateRequest = async ({ userInput, documentType, rowIndex, column, circularNumber, id, rcm_title,rcm_name ,subject}) => {
    try {
      // Show "In Progress" instantly
      setCurrentData(prev => {
        const updated = [...prev];
        const actualIndex = updated.findIndex(row => row.circularNumber === circularNumber);
        
        if (actualIndex !== -1) {
          updated[actualIndex] = {
            ...updated[actualIndex],
            [column]: "In Progress"
          };
        }
        
        return updated;
      });
  
      if (column === "rcm_status") {
        toast.info(`RCM generation started for ${rcm_name || subject}`);
      } else if (column === "checklist_status") {
        toast.info(`Checklist generation started for ${circularNumber}`);
      } else {
        toast.info("Generation started...");
      }
  
      const sessionToken = document.cookie.replace(
        /(?:(?:^|.*;\s*)sessionToken\s*=\s*([^;]*).*$)|^.*$/,
        "$1"
      );
  
      let payload = { 
        user_input: userInput,
        id: id  // 👈 Add id to base payload
      };
      if (rcm_title) {
        payload.rcm_title = rcm_title;  // 👈 Add to payload
      }
      // For RCM only → add document_type
      if (column === "rcm_status") {
        payload.document_type = documentType;
  
        if (config.SAAS_DEPLOYMENT) {
          payload.domain = selectedDomains.includes("Other")
            ? [...selectedDomains.filter((d) => d !== "Other"), customDomain]
            : selectedDomains;
        }
      }
  
      const response = await fetch(config.RESPONSE_API, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": sessionToken
        },
        body: JSON.stringify(payload)
      });
  
      if (response.status === 401) {
        const errorResponse = await response.json();
  
        if (window.confirm("Session expired. Please log in again. Click Login to continue.")) {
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
          if (authType === "Microsoft") logoutUrl = "/microsoft/logout";
          else if (authType === "Google") logoutUrl = "/google/logout";
          else throw new Error("Unknown authentication type");
  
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
  
        // Update status back to pending
        setCurrentData(prev => {
          const updated = [...prev];
          updated[rowIndex] = { ...updated[rowIndex], [column]: "Pending" };
          return updated;
        });
  
        return; // Stop execution
      }
      const body = await response.json();
   
      if (response.status === 200) {
        await handleBrowseSubmit(searchMode);
      }

      if (response.status === 202) {
        // const body = await response.json();
        const taskID = body.taskID;
      

        if (!taskID) throw new Error("Task ID missing from 202 response");

        await handleBrowseSubmit(searchMode);
        await pollTaskStatus(taskID, column, circularNumber);
        

        return;
      }
      if (response.ok && body?.content) {
        markComplete(column, circularNumber);
        if (column === "rcm_status") {
          toast.success(`RCM generation for ${rcm_name || subject} completed`);
        } else if (column === "checklist_status") {
          toast.success(`Checklist generation for ${circularNumber} completed`);
        } else {
          toast.success("Generation completed!");
        }

        // Add delay to ensure database commits are complete
        await new Promise(res => setTimeout(res, 1000));
        return;
      }
  
      throw new Error("Unknown response format");
    } catch (err) {
      console.error(err);
      if (column === "rcm_status") {
        toast.error(`RCM generation for ${rcm_name || subject} failed`);
      } else if (column === "checklist_status") {
        toast.error(`Checklist generation for ${circularNumber} failed`);
      } else {
        toast.error("Generation failed");
      }
      revertToPending(column, circularNumber);
    }
  };
  
  const apiResponseColumns = [

    
    {
      field: "serialNumber",
      headerName: "Sr. No.",
      width: 60,
      sortable: false,
      renderCell: (params) => params.row.serialNumber,
    },

    {
      field: "circularNumber",
      headerName: "Circular Number",
      flex: 2,
      renderCell: (params) => (
        <div
          title={params.value}
          style={{
            whiteSpace: "nowrap",
            overflow: "hidden",
            textOverflow: "ellipsis",
          }}
        >
          {params.value}
        </div>
      ),
    },

    {
      field: "subject",
      headerName: "Title",
      flex: 1,
      width: 90,
      renderCell: (params) => (
        <div
          title={params.value}
          style={{
            whiteSpace: "nowrap",
            overflow: "hidden",
            textOverflow: "ellipsis",
          }}
        >
          {params.value}
        </div>
      ),
    },
    { field: "document_type", headerName: "Document Type", flex: 1 },
    ...(haveAccess ? [{
      field: "regulator",
      headerName: "Regulator",
      flex: 1,
      width: 90,
      renderCell: (params) => (
        <div
          title={params.value}
          style={{
            whiteSpace: "nowrap",
            overflow: "hidden",
            textOverflow: "ellipsis",
          }}
        >
          {params.value}
        </div>
      ),
    }] : []),

      

    ...(hasRegulatorInList
      ? [
          // console.log(regulator),
          // {
          //   field: "upload_status",
          //   headerName: "Upload Status",
          //   flex: 1,
          //   width: 90,
          //   renderCell: (params) => (
          //     <div
          //       title={params.value}
          //       style={{
          //         whiteSpace: "nowrap",
          //         overflow: "hidden",
          //         textOverflow: "ellipsis",
          //       }}
          //     >
          //       {params.value}
          //     </div>
          //   ),
          // },

          // {
          //   field: "documents",
          //   headerName: "SOP Title",
          //   width: 300,
          //   renderCell: (params) => {
          //     const documents = params.row.documents || [];
              
          //     if (documents.length === 0) {
          //       const subject = params.row.subject || "-";
          //       const pdfUrl = params.row.pdf_url;
                
          //       if (pdfUrl && pdfUrl !== "#" && subject !== "-") {
          //         return (
          //           <a
          //             onClick={() => openPdfInMinimizedWindow2(pdfUrl)}
          //             target="_blank"
          //             rel="noopener noreferrer"
          //             style={{
          //               color: 'blue',
          //               textDecoration: 'none',
          //               fontSize: '0.9em',
          //               cursor: 'pointer',  
          //               display: 'block',
          //               padding: '2px 0',
          //             }}
          //             title={subject}
          //           >
          //             1. {subject}
          //           </a>
          //         );
          //       }
                
          //       return <span>1. {subject}</span>;
          //     }
              
          //     return (
          //       <div style={{ 
          //         display: 'flex', 
          //         flexDirection: 'column', 
          //         gap: '4px',
          //         padding: '8px 0',
          //       }}>
          //         {documents.map((doc, index) => (
          //           <a
          //             key={index}
          //             onClick={() => openPdfInMinimizedWindow2(doc.pdf_url)}
          //             target="_blank"
          //             rel="noopener noreferrer"
          //             style={{
          //               color: 'blue',
          //               textDecoration: 'none',
          //               fontSize: '0.9em',
          //               cursor: 'pointer',  
          //               display: 'block',
          //               padding: '2px 0',
          //             }}
          //             title={doc.subject}
          //           >
          //             {index + 1}. {doc.subject}
          //           </a>
          //         ))}
          //       </div>
          //     );
          //   },
          // },
          {
            field: "documents",
            headerName:
              searchMode === "RCM_for_Transcript"
                ? "Transcript Title"
                : "SOP Title",
            width: 300,
            renderCell: (params) => {
              const documents = params.row.documents || [];
              const subject = params.row.subject || "-";
              const pdfUrl = params.row.pdf_url;
          
              const handleClick = (e, url) => {
                e.preventDefault();
          
                if (searchMode === "RCM_for_Transcript") {
                  handleOpenDocument(url);
                } else {
                  openPdfInMinimizedWindow2(url);
                }
              };
          
              // 🔹 Case 1: No documents array
              if (documents.length === 0) {
                if (pdfUrl && pdfUrl !== "#" && subject !== "-") {
                  return (
                    <a
                      href="#"
                      onClick={(e) => handleClick(e, pdfUrl)}
                      style={{
                        color: "blue",
                        textDecoration: "none",
                        fontSize: "0.9em",
                        cursor: "pointer",
                        display: "block",
                        padding: "2px 0",
                      }}
                      title={subject}
                    >
                      1. {subject}
                    </a>
                  );
                }
          
                return <span>1. {subject}</span>;
              }
          
              // 🔹 Case 2: Multiple documents
              return (
                <div
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    gap: "4px",
                    padding: "8px 0",
                  }}
                >
                  {documents.map((doc, index) => (
                    <a
                      key={index}
                      href="#"
                      onClick={(e) => handleClick(e, doc.pdf_url)}
                      style={{
                        color: "blue",
                        textDecoration: "none",
                        fontSize: "0.9em",
                        cursor: "pointer",
                        display: "block",
                        padding: "2px 0",
                      }}
                      title={doc.subject}
                    >
                      {index + 1}. {doc.subject}
                    </a>
                  ))}
                </div>
              );
            },
          },
          

          {
            field: "rcm_status",
            headerName: "Status",
            width: 140,
            renderCell: (params) => {
            
              const displayStatus = params.value;
              return (
                <div style={{ display: "flex", flexDirection: "column"}}>
                 {displayStatus === "In Progress" && (
                    <span
                      style={{
                        fontWeight: 600,
                        textAlign: "center",
                        color: "orange",
                      }}
                    >
                      {displayStatus}
                    </span>
                  )}
          
          {displayStatus === "Pending" && (
              <button
                disabled={
                  !canShowUploadButton ||
                  !selectedRowsData.some(row => row.id === params.row.id) ||
                  selectedRowsData.length > 1
                }
                title={
                  !canShowUploadButton
                    ? " This feature is available only to users with Regulator Admin access. Please contact your Super Admin to get the required permissions."
                    : ""
                }
                className="generate-status-button"
                style={{
                  padding: "6px 12px",
                  fontSize: "12px",
                  fontWeight: 600,
                  borderRadius: "4px",
                  border: "none",
                  background:
                    !canShowUploadButton ||
                    !selectedRowsData.some(row => row.id === params.row.id) ||
                    selectedRowsData.length > 1
                      ? "rgba(49, 125, 232, 0.3)"
                      : "#317de8",
                  color: "#ffffff",
                  cursor:
                    !canShowUploadButton ||
                    !selectedRowsData.some(row => row.id === params.row.id) ||
                    selectedRowsData.length > 1
                      ? "not-allowed"
                      : "pointer",
                  minWidth: "60px",
                  textAlign: "center",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontFamily: "'Manrope', sans-serif",
                }}
                onClick={() => {
                  if (
                    canShowUploadButton &&
                    selectedRowsData.some(row => row.id === params.row.id) &&
                    selectedRowsData.length === 1
                  ) {
                    handleGenerateRCM(params.row.id);
                  }
                }}
              >
                Generate
              </button>
            )}

          
                  {displayStatus === "Complete" && (
                  <button
                  style={actionBtnStyle}
                      onClick={() => {
                        // For batch entries, pass the batch_id and flag
                        // For individual documents, pass the document id
                        const isBatchEntry = params.row.entry_type === 'batch';
                        const idToPass = isBatchEntry
                          ? params.row.actual_batch_id
                          : params.row.id;
                        const batchDocumentIds = isBatchEntry ? params.row.batch_document_ids : null;
                        handleShowRCM(params.row.circularNumber, idToPass, isBatchEntry, batchDocumentIds);
                      }}
                    >
                      {/* View */}
                      <img src={eyeIcon} alt="View" style={{ width: "24px", height: "24px" }} />
                    </button>
                  )}
                </div>
              );
            },
          },


          // {
          //   field: "checklist_timestamp",
          //   headerName: "Checklist Timestamp",
          //   flex: 1,
          //   width: 90,
          //   renderCell: (params) => (
          //     <div
          //       title={params.value}
          //       style={{
          //         whiteSpace: "nowrap",
          //         overflow: "hidden",
          //         textOverflow: "ellipsis",
          //       }}
          //     >
          //       {params.value}
          //     </div>
          //   ),
          // },

          {
            field: "document_uploader",
            headerName: "Created By",
            width: 150,
            renderCell: (params) => (
              <div
                title={params.value}
                style={{
                  whiteSpace: "nowrap",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                }}
              >
                {params.value}
              </div>
            ),
          },

          {
            field: "date",
            headerName: "Upload Date",
            width: 200,
            renderCell: (params) => {
              const dateValue = params.value;
              const entryType = params.row.entry_type;
              const rcmCreationDate = params.row.rcm_creation_date;
              const checklistTimestamp = params.row.checklist_timestamp;

              // For batch entries (entry_type='batch'), show rcm_creation_date
              // For individual documents (entry_type !== 'batch'), show checklist_timestamp
              const timestamp = (entryType === 'batch' && rcmCreationDate)
                ? rcmCreationDate
                : checklistTimestamp;

              return (
                <div
                  title={`${dateValue}${timestamp && timestamp !== '-' ? ` ${timestamp}` : ''}`}
                  style={{
                    whiteSpace: "nowrap",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                  }}
                >
                  {timestamp}
                 
                </div>
              );
            },
          },

          {
            field: "checklist_status",
            headerName: "Status",
            width: 120,
            renderCell: (params) => {
              const status = params.value;
              const isBatchRow = params.row.batch_id !== null;
              const uploadStatus = params.row.upload_status;
          
              // 🔴 Batch row → NA only
              // if (isBatchRow) {
              //   return (
              //     <span
              //       style={{
              //         fontWeight: 600,
              //         textAlign: "center",
              //         color: "#666",
              //       }}
              //     >
              //       NA
              //     </span>
              //   );
              // }
          
              // 🟢 Non-batch row (batch_id === null) → show buttons
              return (
                <div style={{ display: "flex", flexDirection: "column" }}>
                  {status === "In Progress" && (
                    <span
                      style={{
                        fontWeight: 600,
                        textAlign: "center",
                        color: "orange",
                      }}
                    >
                      {status}
                    </span>
                  )}
          
          {status === "Pending" && (
                  <button
                    className="generate-status-button"
                    disabled={!canShowUploadButton || selectedRowsData.length > 1}
                    title={
                      !canShowUploadButton
                        ? " This feature is available only to users with Regulator Admin access. Please contact your Super Admin to get the required permissions."
                        : ""
                    }
                    style={{
                      padding: "6px 12px",
                      fontSize: "12px",
                      fontWeight: 600,
                      borderRadius: "4px",
                      border: "none",
                      background:
                        !canShowUploadButton || selectedRowsData.length > 1
                          ? "rgba(49, 125, 232, 0.3)"
                          : "#317de8",
                      color: "#ffffff",
                      cursor:
                        !canShowUploadButton || selectedRowsData.length > 1
                          ? "not-allowed"
                          : "pointer",
                      minWidth: "60px",
                      textAlign: "center",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontFamily: "'Manrope', sans-serif",
                    }}
                    onClick={() => {
                      if (canShowUploadButton && selectedRowsData.length <= 1) {
                        handleGenerateChecklist(params.row.id);
                      }
                    }}
                  >
                    Generate
                  </button>
                )}

          
                  {status === "Complete" && (
                    <button
                      style={actionBtnStyle}
                      onClick={() => handleShowChecklist(params.row.circularNumber)}
                    >
                      {/* View */}
                      <img src={eyeIcon} alt="View" style={{ width: "24px", height: "24px" }} />
                    </button>
                  )}
                </div>
              );
            },
          },
        ]
      : []),
  ];
  
  const documentColumns = [
    
    ...apiResponseColumns
      .filter((column) => 
        column && 
        column.field !== "documents" &&
        column.field !== "rcm_status"      
      )
      .map((column) => {
        if (column.field === "circularNumber") {
          return {
            ...column,
            renderCell: (params) => (
              <span
                onClick={() => handleCircularNumberClick(params.value)}
                style={{
                  cursor: "pointer",
                  color: "blue",
                }}
              >
                {params.value}
              </span>
            ),
          };
        }
        return column;
      }),
  ];


  const rcmColumns = [
    // Add checkbox column as first column
    ...(hasRegulatorInList && searchMode ? [{
      field: "checkbox",
      headerName: "",
      width: 50,
      sortable: false,
      filterable: false,
      disableColumnMenu: true,
      renderCell: (params) => {
        // Remove checkbox if there are multiple SOP titles (documents.length > 1)
        const documents = params.row.documents || [];
        if (documents.length > 1) {
          return null;
        }
        
        // Check if this row is selected by comparing with persisted data
        const isSelected = selectedRowsData.some(row => row.id === params.row.id);
        
        return (
          <input
            type="checkbox"
            checked={isSelected}
            onChange={(e) => {
              if (e.target.checked) {
                // Multiple row selection - add this row to the selection
                const newRow = {
                  id: params.row.id,
                  rowId: params.row.rowId,
                  circularNumber: params.row.circularNumber,
                };
                // Only add if not already selected
                if (!selectedRowsData.some(row => row.id === params.row.id)) {
                  setSelectedRowsData([...selectedRowsData, newRow]);
                }
              } else {
                // Remove from selection
                setSelectedRowsData(selectedRowsData.filter(row => row.id !== params.row.id));
              }
            }}
            style={{ 
              cursor: "pointer",
              width: "16px",
              height: "16px",
              transform: "scale(1.0)"
            }}
          />
        );
      },
    }] : []),
    ...apiResponseColumns
      .filter(
        (col) =>
          ![
            "subject",
            "document_type",
            "checklist_status",
            "upload_status",
            "regulator", 
            "checklist_timestamp",  
            "checkbox",
            "rcm_status"
          ].includes(col.field)
      )
      .map((col, index) => {
        if (col.field === "circularNumber") {
          return {
            ...col,
            field: "rcm_name",    
            headerName: "RCM Title",
            renderCell: (params) => (
              <div
                title={params.value}
                style={{
                  whiteSpace: "nowrap",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                }}
              >
                {params.value || "-"}
              </div>
            ),
          };
        }
        return col;
      })
      .flatMap((col, index) => {
        // Insert regulator column at position 4 (after 3 columns from apiResponseColumns)
        if (index === 2 && haveAccess) {
          return [
            col,
            {
              field: "regulator",
              headerName: "Regulator",
              flex: 1,
              width: 90,
              renderCell: (params) => (
                <div
                  title={params.value}
                  style={{
                    whiteSpace: "nowrap",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                  }}
                >
                  {params.value}
                </div>
              ),
            }
          ];
        }
        return [col];
      }),
    // Add rcm_status column at the end
    ...apiResponseColumns.filter((col) => col.field === "rcm_status")
  ];


  const transformApiResponse = (apiResponse) => {
  return apiResponse
    .map((item, index) => {
      let circularNumber;
      if (item.meta.table_circular_number && item.meta.table_circular_number !== "NA") {
        circularNumber = item.meta.table_circular_number;
      } else if (item.meta.circular_number && item.meta.circular_number !== "NA") {
        circularNumber = item.meta.circular_number;
      } else if (item.meta.subject && item.meta.subject !== "NA") {
        circularNumber = item.meta.subject;
      } else {
        circularNumber = "NA";
      }

     // FIXED: RCM Status Logic
     let derivedRcmStatus = "Pending";
      
     if (item.meta.rcm_status === true || item.meta.rcm_status === "true") {
       // RCM is complete
       derivedRcmStatus = "Complete";
     } else if (
       item.meta.status &&
       item.meta.status.toLowerCase() === "rcm_processing"
     ) {
       // RCM is being processed
       derivedRcmStatus = "In Progress";
     }
      const hasIndividualRcmName = item.meta.individual_rcm_name && item.meta.individual_rcm_name.trim() !== "";
      const isStandalone = !item.meta.entry_type || item.meta.entry_type !== 'batch';

      let documents = [];
      if (item.meta.entry_type === 'batch') {
        // Batch entry - show all documents in batch
        documents = item.meta.batch_details?.documents?.map((doc) => ({
          subject: doc.subject,
          pdf_url: doc.pdf_url,
          date: doc.date,
        })) || [];
      } else if (isStandalone && derivedRcmStatus === "Complete" && !hasIndividualRcmName) {
        // Standalone doc with RCM but no individual_rcm_name - show subject as fallback
        documents = [{
          subject: item.meta.subject,
          pdf_url: item.meta.pdf_url || "#",
          date: item.meta.date,
        }];
      } else if (item.meta.batch_id) {
        // Individual document in a batch - show their subject
        documents = [{
          subject: item.meta.subject,
          pdf_url: item.meta.pdf_url || "#",
          date: item.meta.date,
        }];
      }

   
      let rcmName = "-";
      if (derivedRcmStatus === "Complete" || derivedRcmStatus === "In Progress") {
        if (item.meta.entry_type === 'batch') {
          // Batch entry - show batch RCM name
          rcmName = item.meta.batch_details?.rcm_name || "-";
        } else {
          rcmName = item.meta.individual_rcm_name || item.meta.subject || "-";
        }
      }

      let checklistStatus = "Pending";
      
      if (item.meta.checklist_status === true || item.meta.checklist_status === "true") {
        // Checklist is complete
        checklistStatus = "Complete";
      } else if (item.meta.status) {
        const statusLower = String(item.meta.status).toLowerCase();
        if (statusLower === "checklist_processing") {
          // Checklist is being processed
          checklistStatus = "In Progress";
        }
      }

      return {
        rowId: item.id,
        id: item.id,
        batch_id: item.meta.batch_id ?? null,
        entry_type: item.meta.entry_type || null,  // Track if this is a batch entry
        actual_batch_id: item.meta.entry_type === 'batch' ? item.meta.batch_id : null,  // Store batch ID for batch entries
        batch_document_ids: item.meta.entry_type === 'batch' && item.meta.batch_details?.documents
          ? item.meta.batch_details.documents.map(doc => doc.id).join(',')
          : null,  // Comma-separated list of document IDs for batch entries
        // serialNumber: index + 1,
        circularNumber,
        rcm_name: rcmName,
        date: item.meta.date,
        parsedDate: new Date(...item.meta.date.split("-").reverse()),
        subject: item.meta.subject,
        pdf_url: item.meta.pdf_url || "#",
        document_type: item.meta.regulator_document_type,
        regulator: item.regulator,
        upload_status: item.meta.status || "-",
        checklist_timestamp: item.meta.checklist_timestamp || "-",
        rcm_creation_date: item.meta.rcm_creation_date || null,
        upload_type: item.meta.upload_type || null,
        document_uploader: item.meta.document_uploader || "-",
        rcm_status: derivedRcmStatus,
        checklist_status: checklistStatus,
        documents,
      };
    })

    .sort((a, b) => {
      // Primary sort: by document date (descending)
      const dateComparison = b.parsedDate - a.parsedDate;
      if (dateComparison !== 0) return dateComparison;

      // Secondary sort: by upload timestamp (descending)
      // For batch entries, use rcm_creation_date; for individual documents, use checklist_timestamp
      const aTimestamp = a.entry_type === 'batch' && a.rcm_creation_date
        ? a.rcm_creation_date
        : a.checklist_timestamp;
      const bTimestamp = b.entry_type === 'batch' && b.rcm_creation_date
        ? b.rcm_creation_date
        : b.checklist_timestamp;

      // Convert timestamps to comparable values (handle "-" case)
      if (aTimestamp === "-" || aTimestamp === null) return 1;
      if (bTimestamp === "-" || bTimestamp === null) return -1;

      // Parse timestamps and compare (format: "DD-MM-YYYY HH:MM:SS")
      const parseTimestamp = (ts) => {
        const [datePart, timePart] = ts.split(' ');
        const [day, month, year] = datePart.split('-');
        return new Date(`${year}-${month}-${day} ${timePart}`);
      };

      return parseTimestamp(bTimestamp) - parseTimestamp(aTimestamp);
    })
    // Assign serial numbers AFTER sorting
    .map((item, index) => ({
      ...item,
      serialNumber: index + 1
    }));
};
  
  
  const [currentData, setCurrentData] = useState([]);
  
  useEffect(() => {
    const transformedData = transformApiResponse(apiResponse);
    setCurrentData(transformedData);
  }, [apiResponse, currentPage, rowsPerPage]);

  const generateRCM = async (documentId, circularNumber) => {
    try {
      await axios.post("/generate_rcm", {
        document_id: documentId,
        circular_number: circularNumber
      });
      return true;
    } catch (err) {
      console.error("RCM API Error:", err);
      return false;
    }
  };
  
  const generateChecklist = async (documentId, circularNumber) => {
    try {
      await axios.post("/generate_checklist", {
        document_id: documentId,
        circular_number: circularNumber
      });
      return true;
    } catch (err) {
      console.error("Checklist API Error:", err);
      return false;
    }
  };
  
  
  const handleGenerateRCM = async (rowId) => {
    const row = currentData.find(r => r.id === rowId);
    if (!row) return;
    const displayName = row.rcm_name !== "-" ? row.rcm_name : row.subject;
    // Use the same API as handleBulkRCMGenerateWithTitle
    handleGenerateRequest({
      userInput: `/rcm ${row.circularNumber}`,
      documentType: selectedRCMDocType,
      circularNumber: row.circularNumber,
      column: "rcm_status",
      id: row.id.toString(),
      rcm_name: displayName,
      subject:row.subject
    });
  };
  
  const handleGenerateChecklist = async (rowId) => {
    const row = currentData.find(r => r.id === rowId);
    if (!row) return;
  
    // Use the same API as handleGenerateRequest but with checklist payload format
    handleGenerateRequest({
      userInput: `/action ${row.circularNumber}`,
      circularNumber: row.circularNumber,
      column: "checklist_status",
      id: row.id.toString(),
    });
  };


  const CustomToolbar = ({ title }) => {
    if (!title) return (
      <div style={{ padding: "10px" }}>
        <GridToolbarExport />
      </div>
    );
  
    return (
      <div>
        {/* 🔹 CENTERED TITLE */}
        <div
          style={{
            textAlign: "center",
            fontWeight: 600,
            fontSize: "16px",
            padding: "12px",
            borderBottom: "1px solid #e0e0e0",
            backgroundColor: "#fafafa",
          }}
        >
          {title}
        </div>
  
        {/* 🔹 EXISTING TOOLBAR CONTENT */}
        <div style={{ padding: "10px" }}>
          <GridToolbarExport />
        </div>
      </div>
    );
  }

  class DzUiComponent {
    constructor() {
      if (this.constructor === DzUiComponent) {
        throw new Error("Abstract classes can't be instantiated.");
      }
    }

    transform(response) {
      throw new Error("Not implemented");
    }
  }

  // class DzChangesUiComponent extends DzUiComponent {
  //   constructor() {
  //     super();
  //   }
  //   transform(response) {
  //     const graphData_unparsed = response["content"];
  //     let botResponse = "";
  //     if (graphData_unparsed.asstresponse === "Error: No context provided.") {
  //       botResponse = setBotResponse(graphData_unparsed.asstresponse);
  //     } else if (graphData_unparsed.asstresponse.includes("No changes found")) {
  //       botResponse = setBotResponse(`No changes for this document`);
  //     } else {
  //       try {
  //         const graphData = JSON.parse(graphData_unparsed.asstresponse);
  //         const title = `Changes made by Circular No. ${graphData.circular[0].name}`;
  //         const graphComponent = <Graph title={title} jsonData={graphData} />;
  //         botResponse = setBotResponse(graphComponent, true);
  //       } catch (error) {
  //         botResponse = setBotResponse(`No changes for this document`);
  //       }
  //     }
  //     setMessages((prevMessages) => [...prevMessages, botResponse]);
  //     setLoading(false);
  //   }
  // }

  class DzChangesUiComponent extends DzUiComponent {
    constructor() {
      super();
    }
  
    transform(response) {
      const graphData_unparsed = response["content"];
      let botResponse = "";
  
      try {
        const graphData = JSON.parse(graphData_unparsed.asstresponse);
        const title = `Changes made by Circular No. ${graphData.circular[0].name}`;
        const graphComponent = <Graph title={title} jsonData={graphData} />;
        botResponse = setBotResponse(graphComponent, true);
      } catch (error) {
        botResponse = setBotResponse(graphData_unparsed.asstresponse);
      }
  
      setMessages((prevMessages) => [...prevMessages, botResponse]);
      setLoading(false);
    }
  }
  

  class DzActionUiComponent extends DzUiComponent {
    constructor() {
      super();
      this.handleSubmit = this.handleSubmit.bind(this);
      this.toggleFormVisibility = this.toggleFormVisibility.bind(this);
      this.isFormVisible = false;
    }

    // let isFormVisible = false;
    toggleFormVisibility = () => {
      this.isFormVisible = !this.isFormVisible;
      const formContainer = document.querySelector(".form-container");
      if (formContainer) {
        formContainer.style.display = this.isFormVisible ? "block" : "none";
      }
    };

    handleSubmit = async (event) => {
      event.preventDefault();
      const actionStatus = event.target.elements.actionStatus.value;
      const comment = event.target.elements.comment.value;
      if (actionStatus === "select-action" || comment.trim() === "") {
        window.alert("Please select action status and provide a comment.");
        return;
      }
      try {
        const sessionToken = document.cookie.replace(
          /(?:(?:^|.*;\s*)sessionToken\s*=\s*([^;]*).*$)|^.*$/,
          "$1"
        );
        const response = await fetch(config.CIRCULAR_ACTION_STATUS, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": sessionToken,
          },
          body: JSON.stringify({
            circular_number: this.actionCirculars.cir_num,
            action_status: actionStatus,
            comment: comment,
          }),
        });

        if (!response.ok) {
          throw new Error("Failed to insert data");
        }
        event.target.reset();
        const responseData = await response.json();
        window.alert("Your submission was successful!");
        this.toggleFormVisibility();
      } catch (error) {
        console.error("Error:", error);
      }
    };

    transform(response) {
      this.actionCirculars = response["content"];
      const cir_num = this.actionCirculars["cir_num"];
      const summary = this.actionCirculars["summary"];
      const action_required = this.actionCirculars["action"];
      const previous_deadline = this.actionCirculars["prevdeadline"];
      const new_deadline = this.actionCirculars["newdeadline"];
      const actionTable = (
        <table
          className="compliance-table"
          style={{ borderCollapse: "collapse", width: "95%" }}
        >
          <thead>
            <tr style={{ backgroundColor: "#f2f2f2" }}>
              <th
                style={{
                  padding: "8px",
                  textAlign: "center",
                  borderBottom: "1px solid #ddd",
                }}
              >
                Action Required
              </th>
              <th
                style={{
                  padding: "8px",
                  textAlign: "center",
                  borderBottom: "1px solid #ddd",
                }}
              >
                Previous Deadline
              </th>
              <th
                style={{
                  padding: "8px",
                  textAlign: "center",
                  borderBottom: "1px solid #ddd",
                }}
              >
                New Deadline
              </th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td style={{ padding: "8px", borderBottom: "1px solid #ddd" }}>
                {action_required}
              </td>
              <td style={{ padding: "8px", borderBottom: "1px solid #ddd" }}>
                {previous_deadline}
              </td>
              <td style={{ padding: "8px", borderBottom: "1px solid #ddd" }}>
                {new_deadline}
              </td>
            </tr>
          </tbody>
        </table>
      );

      let botResponse = {
        text: (
          <div>
            <h3 style={{ color: "#333" }}>{cir_num}</h3>
            <p style={{ marginBottom: "20px" }}>
              {" "}
              <strong>Summary: </strong> {summary}
            </p>
            {actionTable}
            <img
              src={process.env.PUBLIC_URL + "/chatbot.png"}
              alt="Comment"
              className="comment-btn"
              onClick={this.toggleFormVisibility}
            />
            <form
              onSubmit={(event) => this.handleSubmit(event)}
              className="form-container"
              style={{ display: "none" }}
            >
              <div className="form-action">
                <label htmlFor="actionStatus">Action Status:</label>
                <select
                  name="actionStatus"
                  id="actionStatus"
                  className="action-status-dropdown"
                >
                  <option value="select-action">Select Action Status</option>
                  <option value="completed">Completed</option>
                  <option value="incomplete">Incomplete</option>
                </select>
              </div>
              <div className="form-comment">
                <label htmlFor="comment">Comment:</label>
                <textarea
                  id="comment"
                  name="comment"
                  className="comment-input"
                  rows="4"
                  cols="50"
                  placeholder="Add your comment here..."
                ></textarea>
              </div>
              <button type="submit" className="form-submit-button">
                Submit
              </button>
            </form>
          </div>
        ),
        isTable: true,
      };
      setMessages((prevMessages) => [...prevMessages, botResponse]);
      setLoading(false);
    }
  }

  class DzTextUiComponent extends DzUiComponent {
    constructor() {
      super();
    }
    async transform(res) {
      try {
        const content = res["content"];
        const asstResponse = content["asstresponse"];

        let botResponse = {};
        if (asstResponse.includes("<script")) {
          const scriptUrlRegex = /<script.*?src=["'](.*?)["']/;
          const match = asstResponse.match(scriptUrlRegex);
          if (match) {
            const scriptUrl = match[1];
            const proxyUrl = "https://cors.bridged.cc/";
            const response = await fetch(proxyUrl + scriptUrl);
            const scriptContent = await response.text();

            botResponse = {
              text: (
                <span>
                  <ReactMarkdown>{scriptContent}</ReactMarkdown>
                </span>
              ),
            };
          } else {
            console.error("Script URL not found in the response");
            botResponse = {
              text: (
                <span>
                  {/* <div dangerouslySetInnerHTML={{ __html: asstResponse }} /> */}
                  <ReactMarkdown>{asstResponse}</ReactMarkdown>
                </span>
              ),
            };
          }
        } else {
          console.error("Gist file not found");
          botResponse = {
            text: (
              <span>
                {/* <div dangerouslySetInnerHTML={{ __html: asstResponse }} /> */}
                <ReactMarkdown>{asstResponse}</ReactMarkdown>
                {config.SAAS_DEPLOYMENT && (
                <text className="perplexity">powered by perplexity</text>
                )}
              </span>
            ),
          };
        }
        setMessages((prevMessages) => [...prevMessages, botResponse]);
        setLoading(false);
      } catch (error) {
        console.error("Error in transforming search UI component:", error);
        return setBotResponse("Error: Failed to process response data.");
      }
    }
  }

  class DzCompareUiComponent extends DzUiComponent {
    constructor() {
      super();
      this.state = {
        comparisonResult: null,
      };
  
      // Bind the transform method to the current instance of the class
      this.transform = this.transform.bind(this);
    }
  
    async transform(res) {
      console.log(res);
      try {
        const content = res.content;
        const comparisonResult = res;
        setMessages((prevMessages) => [
          ...prevMessages,
          {
            text: (
              <CompareDocumentComponent comparisonResult={comparisonResult} />
            ),
          },
        ]);
  
        // this.setState({ comparisonResult }); 
      } catch (error) {
        console.error("Error in transforming comparison UI component:", error);
      }
    }
  
    render() {
      const { comparisonResult } = this.state;
  
      return (
        <div>
          {comparisonResult ? (
            <CompareDocumentComponent comparisonResult={comparisonResult} />
          ) : (
            <p>Loading...</p>
          )}
        </div>
      );
    }
  }
  

  class DzReferencesUiComponent extends DzUiComponent {
    constructor() {
      super();
    }
    transform(response) {
      try {
        const graphData_unparsed = response["content"];
        let botResponse;
        if (graphData_unparsed.asstresponse === "Error: No context provided.") {
          botResponse = setBotResponse(graphData_unparsed.asstresponse);
        } else if (
          graphData_unparsed.asstresponse.includes(
            "No relationships for this document"
          )
        ) {
          botResponse = setBotResponse(`No references for this document`);
        } else {
          const graphData = JSON.parse(graphData_unparsed.asstresponse);
          const title = `References for Circular No. ${graphData.circular[0].name}`;
          const graphComponent = <Graph title={title} jsonData={graphData} />;
          botResponse = setBotResponse(graphComponent, true);
        }
        setMessages((prevMessages) => [...prevMessages, botResponse]);
        setLoading(false);
        return botResponse;
      } catch (error) {
        return setBotResponse(`No references for this document`);
      }
    }
  }

  class DzSonarUiComponent extends DzUiComponent {
    constructor() {
      super();
    }
  
    transform(res) {
      try {
        const assistantMessages = res;
        const content = assistantMessages["content"];
        const asstResponse = content["asstresponse"];
        const pdfLinks = content["pdf_link"];
        const QA_context = content["qa_context"];
        setQAContext(`${QA_context}`);
  
        const botResponse = {
          text: (
            <span>
              {pdfmodalOpen && (
                <PdfModalPage pdfUrl={selectedPdfUrl} onClose={closePdfModal} />
              )}
              {/* Assistant response rendered using Markdown */}
              <ReactMarkdown>{asstResponse}</ReactMarkdown>
              <br />
  
              {/* List of PDF links if present */}
              {pdfLinks && pdfLinks.length > 0 && (
                <div>
                  <strong>Source PDFs:</strong>
                  <ul className="sonar-pdf-list">
                    {pdfLinks.map((pdfLink, index) => (
                      <li key={index}>
                        <a
                          href={pdfLink}
                          onClick={(e) => openPdfInMinimizedWindow(e, pdfLink)}
                        >
                          {index + 1}
                        </a>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
               {config.SAAS_DEPLOYMENT && (
                <text className="perplexity">powered by perplexity</text>
                )}
            </span>
            
          ),
        };
  
        setMessages((prevMessages) => [...prevMessages, botResponse]);
        setLoading(false);
      } catch (error) {
        console.error("Error in DzSonarUiComponent:", error);
        setBotResponse("Error: Failed to process DzSonarUiComponent response.");
      }
    }
  }
  

  class DzSearchUiComponent extends DzUiComponent {
    constructor() {
      super();
    }

    transform(res) {
      try {
        const assistantMessages = res;
        const content = assistantMessages["content"];
        const asstResponse = content["asstresponse"];
        const pdfLinks = content["pdf_link"];
        const pageNumbers = content["page_num"];
        const distances = content["distance"];
        const pdfNames = content["pdf_name"] || [];
        const docIds = content["doc_id"];
        const QA_context = content["qa_context"];
        setQAContext(`${QA_context}`);

        let botResponse = {
          text: (
            <span>
              {pdfmodalOpen && (
                <PdfModalPage pdfUrl={selectedPdfUrl} onClose={closePdfModal} />
              )}
              {/* <div dangerouslySetInnerHTML={{ __html: asstResponse }} style={{ whiteSpace: 'pre-wrap' }} /> */}
              <ReactMarkdown>{asstResponse}</ReactMarkdown>
              <br />
              {pdfLinks && pdfLinks.length > 0 && (
                <div>
                  <table className="pdf-table">
                    <thead>
                      <tr>
                        <th>Sr. Number</th>
                        <th>FILE Name</th>
                        <th>Page/Row Number</th>
                        <th>Date</th>
                        <th>Download</th>
                      </tr>
                    </thead>
                    <tbody>
                      {pdfLinks.map((pdfLink, index) => (
                        <tr key={index}>
                          <td>{index + 1}</td>
                          <td>
                            <a
                              href={pdfLink}
                              onClick={(e) =>
                                openPdfInMinimizedWindow(e, pdfLink)
                              }
                            >
                              {pdfNames[index] || `PDF ${index + 1}`}
                            </a>
                          </td>
                          <td>{pageNumbers[index]}</td>
                          <td>{distances[index]}</td>
                          <td>
                            <a
                              href={pdfLink}
                              download
                              target="_blank"
                              rel="noopener noreferrer"
                            >
                              <FontAwesomeIcon icon={faArrowDown} />
                            </a>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </span>
          ),
        };

        {
          pdfUrl && (
            <div className="pdf-viewer-container">
              <button onClick={closePdfViewer}>Close PDF Viewer</button>
              <div className="pdf-viewer">
                <Document file={pdfUrl}>
                  <Page pageNumber={1} />
                </Document>
              </div>
            </div>
          );
        }
        setMessages((prevMessages) => [...prevMessages, botResponse]);
        setLoading(false);
      } catch (error) {
        console.error("Error in transforming search UI component:", error);
        return setBotResponse("Error: Failed to process response data.");
      }
    }
  }

  class ParentComponent extends React.Component {
    constructor(props) {
      super(props);
      this.state = {
        isPdfViewerOpen: false,
        pdfUrl: null,
      };
    }

    updatePdfViewerState = (isPdfViewerOpen, pdfUrl) => {
      this.setState({ isPdfViewerOpen, pdfUrl });
    };

    render() {
      const { isPdfViewerOpen, pdfUrl } = this.state;

      return (
        <div>
          <DzSearchUiComponent
            updatePdfViewerState={this.updatePdfViewerState}
          />
          {isPdfViewerOpen && pdfUrl && (
            <div className="pdf-viewer-container">
              <button onClick={this.closePdfViewer}>Close PDF Viewer</button>
              <div className="pdf-viewer">
                <Document file={pdfUrl}>
                  <Page pageNumber={1} />
                </Document>
              </div>
            </div>
          )}
        </div>
      );
    }
  }
  const handlepdfClick = (pdfUrl) => {
    openPdfInModal(pdfUrl);
  };

  const [compareTableComponent, setCompareTableComponent] = useState(null);

  const handleUploadFilesClick = () => {
    const newMessage = {
      isUser: true,
      text: "/comparedoc_upload"
    };
    setMessages((prevMessages) => [...prevMessages, newMessage]);
    setFileUploadVisible(true);
  };
  
  
  class DzCompareTableUiComponent extends DzUiComponent {
    constructor() {
      super();
    }
  
    async fetchData() {
      setLoading(true);
      setCompareErrorMessage("");
      controllerRefSend.current = new AbortController();
      const signal = controllerRefSend.current.signal;
      try {
        const response = await fetch(config.BROWSE_COMPAREDOC_RESULT);
        if (!response.ok) {
          throw new Error(`HTTP error! Status: ${response.status}`);
        }
  
        const data = await response.json();
        if (!data.result || data.result.length === 0) {
          setResultData([]);
          setCompareErrorMessage("No result found.");
        } else {
          this.transform(data.result);
        }
      } catch (error) {
        console.error("Error fetching results:", error);
        setCompareErrorMessage("Error fetching results. Please try again.");
      } finally {
        setLoading(false);
      }
    }
  
    transform(data) {
      const compareTableData = data.map((item, index) => ({
        id: index + 1,
        doc1_name: item.doc1_name,
        doc1_url: item.doc1_url,
        doc2_name: item.doc2_name,
        doc2_url: item.doc2_url,
        // lob: item.lob,
        username: item.username,
        date: item.date,
        end_time: item.end_time,
        start_time:item.start_time,
        status: item.status,
        doc1_id: item.doc1_id,
        doc2_id: item.doc2_id,
      }));
  
      const columns = [
        {
          field: "doc1_name",
          headerName: "Doc1 Name",
          width: 250,
          renderCell: (params) => (
            <Tooltip title={params.value} arrow>
            <a href={params.row.doc1_url} target="_blank" rel="noopener noreferrer" className="doc-link">
              {params.value}
            </a>
            </Tooltip>
          ),
        },
        {
          field: "doc2_name",
          headerName: "Doc2 Name",
          width: 250,
          renderCell: (params) => (
            <Tooltip title={params.value} arrow>
            <a href={params.row.doc2_url} target="_blank" rel="noopener noreferrer" className="doc-link">
              {params.value}
            </a>
            </Tooltip>
          ),
        },
        // { field: "lob", headerName: "LOB", width: 100 },
        { field: "username", headerName: "Username", width: 250 },
        { field: "date", headerName: "Date", width: 200 },
        {
          field: "processing_time",
          headerName: "Processing Time Taken",
          width: 200,
          renderCell: (params) => {
            const dateStr = "1970-01-01"; 
            const startTime = new Date(`${dateStr}T${params.row.start_time}`);
            const endTime = new Date(`${dateStr}T${params.row.end_time}`);
          
            if (isNaN(startTime) || isNaN(endTime)) return "N/A";
          
            const timeTaken = Math.abs(endTime - startTime) / 1000; 
            return `${timeTaken} sec`;
          },
        },
        {
          field: "status",
          headerName: "Status",
          width: 150,
          renderCell: (params) => {
            const { doc1_id, doc2_id, status } = params.row;
            return status === "completed" ? (
              <button className="complete-button" onClick={() => handleCompareDocuments(doc1_id, doc2_id)}>
                Complete
              </button>
            ) : (
              status
            );
          },
        },
      ];
  
      let botResponse = {
        text: (
          <div>
      
            <div style={{ height: "auto", width: "auto",alignSelf: "center" }}>
              <DataGrid
                rows={compareTableData}
                columns={columns}
                pageSize={20}
                pagination={true}
                autoHeight
                rowsPerPageOptions={[20, 50, 100]}
              />
            </div>
          </div>
        ),
        isTable: true,
      };
      setMessages((prevMessages) => [...prevMessages, botResponse]);
    }
  }
  
 
  
  class DzTableUiComponent extends DzUiComponent {
    constructor() {
      super();
    }
    transform(response) {
      const responseData = response;
      const content = responseData["content"];
      const circular_list = content["circular_list"];
      const date = content["date_list"];
      const title = content["title_list"];
      const deadline = content["deadline_list"];
      const recipients = content["recipient_list"];
      const sender = content["sender_list"];
      const pdf_url = content["pdf_url"];

      const circularTableData = circular_list.map((circular, index) => ({
        id: index + 1,
        Circular: circular,
        Date: date[index],
        Title: title[index],
        Deadline: deadline[index],
        // Status: status[index],
        Recipients: recipients[index],
        Sender: sender[index],
        Pdf_url: pdf_url[index],
      }));

      const circularTable = (
        <table className="compliance-table">
          <thead>
            <tr>
              <th>Circular</th>
              <th>Date</th>
              <th>Title</th>
            </tr>
          </thead>
          <tbody>
            {circularTableData.map((row, index) => (
              <tr key={index}>
                <td>{row.Circular}</td>
                <td>{row.Date}</td>
                <td>{row.Title}</td>
              </tr>
            ))}
          </tbody>
        </table>
      );
      const CustomToolbar = () => {
        return (
          <div style={{ padding: "10px" }}>
            <GridToolbarExport />
          </div>
        );
      };

      const CustomCell = (params) => (
        <div className="compliance-dropdown">
          <a
            href="#"
            onClick={(e) => {
              handleCircularClick2(params.row.Pdf_url);

              handleCircularClick(e, params.value, params.row.Date);
            }}
          >
            {params.value}
          </a>
          <div className="dropdown-content">
            <a
              href="#"
              onClick={(e) => {
                e.preventDefault();
                handleCircularClick(e, params.value, params.row.Date);
                setInputText("/references");
              }}
            >
              What are the documents referred?
            </a>
            <a
              href="#"
              onClick={(e) => {
                e.preventDefault();
                handleCircularClick(e, params.value, params.row.Date);
                setInputText("/changes");
              }}
            >
              What are the documents changed?
            </a>
            <a
              href="#"
              onClick={(e) => {
                e.preventDefault();
                handleCircularClick(e, params.value, params.row.Date);
                setInputText("/checklist");
              }}
            >
              What are the main checklist item(s)?
            </a>
          </div>
        </div>
      );
      let botResponse = {
        text: (
          <div>
            <span>
              Below is the list of circulars that you requested.
              <br />
              You can navigate through all the circulars from this table. Use
              any of the following commands to find out more about the
              circulars: <br />
              <ul>
                <li>
                  /checklist -- What are the checklist items mentioned in the
                  circular?
                </li>
                <li>
                  /references -- What all Circulars/Acts/Regulations are
                  referred in this circular?{" "}
                </li>
                <li>
                  /changes -- What are the changes mentioned in this circular?{" "}
                </li>
              </ul>
            </span>
            <br />
            <span className="headClass">Circulars:</span>
            <div style={{ height: 500, width: "100%", overflow:"scroll" }}>
              <DataGrid
                rows={circularTableData}
                columns={[
                  {
                    field: "id",
                    headerName: "Sr.Number",
                    width: 80,
                    flex: 1,
                    hide: true,
                    height: 100,
                  },
                  {
                    field: "Circular",
                    headerName: "Circular",
                    cellClassName: "circularStyle",
                    renderCell: CustomCell,
                    height: 300,
                    width: 100,
                    flex: 3,
                  },
                  {
                    field: "Date",
                    headerName: "Date",
                    width: 100,
                    type: "date",
                    height: 100,
                    valueGetter: (params) => {
                      const [day, month, year] = params.value.split("-");
                      return new Date(year, month - 1, day);
                    },
                  },
                  {
                    field: "Title",
                    headerName: "Title",
                    flex: 4,
                    width: 100,
                    height: 100,
                  },
                ]}
                pageSize={20}
                pagination={true}
                autoHeight
                rowsPerPageOptions={[20, 50, 100]}
                onRowClick={(params) => {}}
                components={{
                  Toolbar: CustomToolbar,
                }}
              />
            </div>
          </div>
        ),
        isTable: true,
      };
      setMessages((prevMessages) => [...prevMessages, botResponse]);
      setLoading(false);
    }
  }
  class DzCircularUiComponent extends DzUiComponent {
    constructor() {
      super();
    }
    transform(response) {
      try {
        const content = response["content"];
        const circularMetadata = content["circular_metadata"];
        const referencesContent = content["references"];
        const changesContent = content["changes"];
        const actionContent = content["action"];
        if (!fileUploadVisible) {
        setQAContext(
          `${circularMetadata["name"]} (${circularMetadata["regulator"]})`
        );
      }
        const circularTable = (
          <div className="circular-metadata">
            <span className="headClasss">Circular Metadata:</span>
            <div>
              <div className="metadata-part">
                Name:
                <a
                  href={circularMetadata["path"]}
                  onClick={(e) =>
                    openPdfInMinimizedWindow(e, circularMetadata["path"])
                  }
                >
                  {circularMetadata["name"]}
                </a>
              </div>
              <br />
              <div className="metadata-part">
                Date: {circularMetadata["date"]}
              </div>
              <br />
              <div className="metadata-part">
                Subject: {circularMetadata["subject"]}
              </div>
              <br />
            {circularMetadata["summary"] && (
              <>
                <div className="metadata-part">
                  <strong>Summary:</strong>
                  {Array.isArray(circularMetadata["summary"]) ? (
                    <ul className="summary-list">
                      {circularMetadata["summary"].map((item, index) => (
                        <li key={index} className="summary-item">
                          {item}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <div>{circularMetadata["summary"]}</div>
                  )}
                </div>
                <br />
              </>
            )}
            </div>
          </div>
        );

        let botResponse = {
          text: (
            <div className="bot-response">
              {circularTable}
              <div className="button-containerr">
                {config.SAAS_DEPLOYMENT ? (
                  <button
                    className="action-button"
                    onClick={handleChecklistButtonClick}
                  >
                    Checklist
                  </button>
                ) : (
                  <>
                    <button
                      className="action-button"
                      onClick={handleReferencesButtonClick}
                    >
                      References
                    </button>
        
                    <button
                      className="action-button"
                      onClick={handleChangesButtonClick}
                    >
                      Changes
                    </button>
        
                    <button
                      className="action-button"
                      onClick={handleChecklistButtonClick}
                    >
                      Checklist
                    </button>
                  </>
                )}
              </div>
            </div>
          ),
        };

        setMessages((prevMessages) => [...prevMessages, botResponse]);
        setLoading(false);
      } catch (error) {
        console.error("Error in transforming circular UI component:", error);
        return setBotResponse("Error: Failed to process response data.");
      }
    }

    handleReferencesClick(referencesContent) {
      const referencesUiComponent = new DzReferencesUiComponent();
      referencesUiComponent.transform(referencesContent);
    }

    handleChangesClick(changesContent) {
      const changesUiComponent = new DzChangesUiComponent();
      changesUiComponent.transform(changesContent);
    }

    handleActionClick(actionContent) {
      const actionUiComponent = new DzAuditorUiComponent();
      actionUiComponent.transform(actionContent);
    }
  }



  const [selectedFeedback, setSelectedFeedback] = useState({});

  const handleFeedback = (index, type) => {
    setMessages((prevMessages) =>
      prevMessages.map((message, i) =>
        i === index
          ? { ...message, liked: type === "like", disliked: type === "dislike" }
          : message
      )
    );
    setSelectedFeedback({ messageId: index, type });
    setFeedbackFormVisible(type === "like");
    setDislikeFormVisible(type === "dislike");
  };
  const handleFeedback1 = (
    id,
    type,
    value,
    fieldType,
    document_id,
    Section,
    feedback_category_checklist,
    feedback_details_checklist,
    feedback_category_audit,
    feedback_details_audit,
    correct_response_checklist,
    rating_checklist,
    correct_response_audit,
    rating_audit
  ) => {
    console.log("Clicked:", { id, type, value, fieldType, feedback_category_checklist, feedback_details_checklist, feedback_category_audit, feedback_details_audit });
  
    setMessages((prevMessages) => {
      const updatedMessages = prevMessages.map((message) =>
        message.id === id
          ? { ...message, liked: type === "like", disliked: type === "dislike" }
          : message
      );
      console.log("Updated Messages:", updatedMessages);
      return updatedMessages;
    });

    const feedbackData = {
      document_id,
      type,
      [fieldType]: value,
      ...(fieldType === "AuditSteps" ? { steps_id: id } : { action_id: id }),
      Section,
    };
  
    setSelectedFeedback(feedbackData);
    console.log("Selected Feedback:", feedbackData);
  
    if (type === "like") {
      setFeedbackFormVisible(true);
      setDislikeFormVisible(false);
    } else if (type === "dislike") {
      setFeedbackFormVisible(false);
      if (fieldType === "AuditSteps") {
        setDislikeOption(feedback_category_audit);
        setDislikeDetails(feedback_details_audit);
        setCorrectResponse(correct_response_audit);
        setRating(rating_audit);
      } else if (fieldType === "ChecklistPoint") {
        setDislikeOption(feedback_category_checklist);
        setDislikeDetails(feedback_details_checklist);
        setCorrectResponse(correct_response_checklist);
        setRating(rating_checklist);
      }
      setDislikeFormVisible(true);
    }
  
    const payload = {
      doc_id: document_id,
      ...(fieldType === "ChecklistPoint" ? { checklist_id: id } : { audit_steps_id: id }),
    };
  
    fetch(config.SHOW_INSTANT_CHECKLIST_FEEDBACK, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error("Failed to fetch feedback data");
        }
        return response.json();
      })
      .then((responseData) => {
        console.log("API Response:", responseData);
  
        // Extract values from API response for both feedback types
        const dislikeFeedback = responseData.find((item) => item.feedback_type === "dislike");
        const likeFeedback = responseData.find((item) => item.feedback_type === "like");
  
        if (dislikeFeedback) {
          setDislikeOption(dislikeFeedback.feedback_category);
          setDislikeDetails(dislikeFeedback.feedback_details);
          setRating(dislikeFeedback.rating);
          console.log("Updated Dislike Option:", dislikeFeedback.feedback_category);
          console.log("Updated Dislike Details:", dislikeFeedback.feedback_details);
          console.log("Updated Rating:", dislikeFeedback.rating);
        }
  
        if (likeFeedback) {
          setFeedbackText(likeFeedback.feedback_details);
          console.log("Updated Like Feedback Details:", likeFeedback.feedback_details);
        }
      })
      .catch((error) => {
        console.error("Error fetching feedback data:", error);
      });
  };

  const [thumbsUpClicked, setThumbsUpClicked] = useState(false);
  const [thumbsDownClicked, setThumbsDownClicked] = useState(false);
  const [feedbackFormVisible, setFeedbackFormVisible] = useState(false);
  const [dislikeFormVisible, setDislikeFormVisible] = useState(false);
  const [feedbackText, setFeedbackText] = useState("");
  const [dislikeOption, setDislikeOption] = useState("");
  const [dislikeDetails, setDislikeDetails] = useState("");
  const [rating, setRating] = useState(0);

  const handleThumbsUpClick = () => {
    setThumbsUpClicked(true);
    setThumbsDownClicked(false);
    setFeedbackFormVisible(true);
  };

  const handleThumbsDownClick = () => {
    setThumbsDownClicked(true);
    setThumbsUpClicked(false);
    setDislikeFormVisible(true);
  };

  const resetFeedbackForm = () => {
    setFeedbackText('');
    setDislikeDetails('');
    setDislikeOption('');
    setRating(0);
  };
  const [isExpanded, setIsExpanded] = useState(false);

  const handleFileUpload = (e, fileIndex) => {
    const file = e.target.files[0];
  
    if (!file) return; 
  
    setFiles((prevFiles) => {
      const updatedFiles = [...prevFiles];
      updatedFiles[fileIndex] = file.name; 
      return updatedFiles;
    });
  
    if (fileIndex === 0) {
      setFile1(file);
      setFile1Name(file.name);
    } else if (fileIndex === 1) {
      setFile2(file);
      setFile2Name(file.name);
    }
  };

  const handleDrop = (e, fileIndex) => {
    e.preventDefault(); 
    e.stopPropagation(); 

    const file = e.dataTransfer.files[0];

    if (file) {
      const allowedTypes = [
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
      ];

      if (allowedTypes.includes(file.type)) {
        const fakeEvent = { target: { files: [file] } }; 
        handleFileUpload(fakeEvent, fileIndex);
        fileIndex === 0 ? setFile1Name(file.name) : setFile2Name(file.name);
      } else {
        alert("Only PDF and Word documents (.doc, .docx) are allowed!");
      }
    }
  };

  const fetchComparedDocResults = () => {
    const compareComponent = new DzCompareTableUiComponent();
    compareComponent.fetchData();
  };
  
  const columns = [
    
    {
      field: "doc1_name",
      headerName: "Doc1 Name",
      width: 150,
      renderCell: (params) => (
        <a
          href={params.row.doc1_url}
          target="_blank"
          rel="noopener noreferrer"
          style={{ color: "#1976d2", textDecoration: "none", cursor: "pointer" }}
        >
          {params.value}
        </a>
      ),
    },
    {
      field: "doc2_name",
      headerName: "Doc2 Name",
      width: 150,
      renderCell: (params) => (
        <a
          href={params.row.doc2_url}
          target="_blank"
          rel="noopener noreferrer"
          style={{ color: "#1976d2", textDecoration: "none", cursor: "pointer" }}
        >
          {params.value}
        </a>
      ),
    },
    // { field: "lob", headerName: "LOB", width: 100 },
    { field: "username", headerName: "Username", width: 250 },
    { field: "date", headerName: "Date", width: 200 },
    {
      field: "status",
      headerName: "Status",
      width: 150,
      renderCell: (params) => {
        const { doc1_id, doc2_id, status } = params.row;
  
        return status === "completed" ? (
          <button
            onClick={() => handleCompareDocuments(doc1_id, doc2_id)}
            style={{
              padding: "5px 10px",
              backgroundColor: "#4CAF50",
              color: "white",
              border: "none",
              borderRadius: "5px",
              cursor: "pointer",
            }}
          >
            Complete
          </button>
        ) : (
          status
        );
      },
    },
  ];
  

  const handleTextClick = () => {
    console.log("expand called");
    console.log(isExpanded);
    setIsExpanded(prevState => !prevState);
    console.log(!isExpanded);
  };


  const handleCloseModal = (clear = true, isSubmit = false) => {
    if (clear && !isSubmit) {
      resetFeedbackForm();
      setThumbsUpClicked(false);
      setThumbsDownClicked(false);
    }
    setFeedbackFormVisible(false);
    setDislikeFormVisible(false);
  };

  const handleLikeSubmit = async () => {
    console.log(lastMessage)
    const payload = {
      question: lastMessage.question,
      answer: lastMessage.answer,
      feedback: "like",
      feedback_details: feedbackText,
    };
    console.log(payload)
    console.log(lastMessage)
    if (lastMessage.question.startsWith("/checklist")) {

      console.log("Adding checklist fields to payload...");
  
      const additionalFields = {
        section:selectedFeedback.Section || null,
        doc_id: selectedFeedback.document_id || null,
        checklist_id: selectedFeedback.action_id || null,
        audit_steps_id: selectedFeedback.steps_id || null,
        recommended_checklist_point: selectedFeedback.ChecklistPoint|| null,
        recommended_audit_steps: selectedFeedback.AuditSteps|| null,
      };
      console.log("Additional fields:", additionalFields);
  
      Object.assign(payload, additionalFields);

      console.log("Updated payload with checklist fields:", payload);
    }
    console.log("Final payload before sending to API:", payload);
  
    try {
      const response = await axios.post(config.STORE_LIKE_FEEDBACK, payload);
      console.log("Feedback submitted:", response.data);
      setFeedbackFormVisible(false);
      if (response.status === 200) {
        alert("Thank you for your feedback!");
      }
    } catch (error) {
      console.error("Error submitting feedback:", error);
    }
    resetFeedbackForm();
    setFeedbackFormVisible(false);
  };

  const handleDislikeSubmit = async () => {
    if (!dislikeOption) {
      alert("Please select a feedback option and provide details before submitting.");
      return; 
    }
  
    const payload = {
      question: lastMessage.question,
      answer: lastMessage.answer,
      feedback: "dislike",
      feedback_category: dislikeOption,
      feedback_details: dislikeDetails,
      rating: rating,
      correct_response: correctResponse,
    };
    console.log(selectedFeedback)
    console.log("Base payload:", payload);
    console.log(lastMessage)
    if (lastMessage.question.startsWith("/checklist")) {

      console.log("Adding checklist fields to payload...");
  
      const additionalFields = {
        section:selectedFeedback.Section || null,
        doc_id: selectedFeedback.document_id || null,
        checklist_id: selectedFeedback.action_id || null,
        audit_steps_id: selectedFeedback.steps_id || null,
        recommended_checklist_point: selectedFeedback.ChecklistPoint|| null,
        recommended_audit_steps: selectedFeedback.AuditSteps|| null,
      };
      console.log("Additional fields:", additionalFields);
  
      Object.assign(payload, additionalFields);

      console.log("Updated payload with checklist fields:", payload);
    }
    console.log("Final payload before sending to API:", payload);
  
    try {
      const response = await axios.post(config.STORE_DISLIKE_FEEDBACK, payload);
      console.log("Dislike feedback submitted:", response.data);
      setDislikeFormVisible(false);
      if (response.status === 200) {
        alert("Thank you for your feedback!");
      }
    } catch (error) {
      console.error("Error submitting dislike feedback:", error);
    }
  
    resetFeedbackForm();
    setFeedbackFormVisible(false);
  };
  
  const handleRatingChange = (star) => {
    setRating(star);
  };

  const handleChecklistClick = async (documentId, pageNum, span) => {
    setHighlightData(null); 
    setIsHighlightLoading(true); 
    setOpenImage(true); 
  
    try {
      const sessionToken = document.cookie.replace(
        /(?:(?:^|.;\s)sessionToken\s*=\s*([^;]).$)|^.*$/,
        "$1"
      );
      const pageMatch = pageNum.match(/\d+/);
      const page = pageMatch ? parseInt(pageMatch[0], 10) : 1;
  
      const params = new URLSearchParams({
        id: documentId,
        page_num: page,
        target_span: span
      });
  
      const response = await fetch(`/highlight_span?${params.toString()}`, {
        method: "GET",
        headers: {
          "X-CSRF-Token": sessionToken
        }
      });
  
      if (!response.ok) {
        throw new Error(`Failed to fetch: ${response.status}`);
      }
  
      const json = await response.json();
      console.log("JSON Response:", json);
      setHighlightData(json);
  
    } catch (err) {
      console.error("Error fetching highlight image:", err);
      setHighlightData({ message: "No data found" });
    } finally {
      setIsHighlightLoading(false); 
    }
  };
  class DzAuditorUiComponent extends DzUiComponent {
    constructor() {
      super();
      this.handleSubmit = this.handleSubmit.bind(this);
      this.toggleFormVisibility = this.toggleFormVisibility.bind(this);
      this.isFormVisible = false;
      this.selectedFeedback = {};
      this.showLikeForm = false;
      this.showDislikeForm = false;
     
      this.likeFormRef = React.createRef();
      this.dislikeFormRef = React.createRef();
    }



    toggleFormVisibility = () => {
      this.isFormVisible = !this.isFormVisible;
      const formContainer = document.querySelector(".form-container");
      if (formContainer) {
        formContainer.style.display = this.isFormVisible ? "block" : "none";
      }
    };

    handleSubmit = async (event) => {
      event.preventDefault();
      const actionStatus = event.target.elements.actionStatus.value;
      const comment = event.target.elements.comment.value;
      if (actionStatus === "select-action" || comment.trim() === "") {
        window.alert("Please select action status and provide a comment.");
        return;
      }
      try {
        const sessionToken = document.cookie.replace(
          /(?:(?:^|.*;\s*)sessionToken\s*=\s*([^;]*).*$)|^.*$/,
          "$1"
        );
        const response = await fetch(config.CIRCULAR_ACTION_STATUS, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": sessionToken,
          },
          body: JSON.stringify({
            circular_number: this.actionCirculars.cir_num,
            action_status: actionStatus,
            comment: comment,
          }),
        });

        if (!response.ok) {
          throw new Error("Failed to insert data");
        }

        event.target.reset();
        const responseData = await response.json();
        window.alert("Your submission was successful!");
        this.toggleFormVisibility();
      } catch (error) {
        console.error("Error:", error);
      }
    };
    
    handleDownload = async (jsonResponse, title, uploadType) => {
      try {
        const sessionToken = document.cookie.replace(
          /(?:(?:^|.*;\s*)sessionToken\s*=\s*([^;]*).*$)|^.*$/,
          "$1"
        );
        const sanitizeFilename = (filename) => {
          return filename.replace(/[<>:"/\\|?*]+/g, "_").trim();
        };
        const sanitizedTitle = sanitizeFilename(title);
        const response = await fetch(config.DOWNLOAD_EXCEL, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": sessionToken,
          },
          body: JSON.stringify({
            json_output: jsonResponse,
            title: sanitizedTitle,
            upload_type: uploadType,
          }),
        });

        if (!response.ok) {
          throw new Error("Failed to download");
        }

        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `${sanitizedTitle}.xlsx`;
        link.click();
        window.URL.revokeObjectURL(url);

        window.alert("Download successful!");
      } catch (error) {
        console.error("Error in handleDownload:", error);
        window.alert("Download failed!");
      }
    };

    async transform(res) {
      try {
        const content = res["content"];
        const asstResponse = content["asstresponse"];
        const document_id = content["document_id"];
        const title = content["title"];
        const pdf_path = content["pdf_path"];
        const uploadType = content["upload_type"];
        const json_response = content["json_output"];
        const content_type = res["content_type"];
        const sanitizedPdfPath = DOMPurify.sanitize(pdf_path);
        const sanitizedasstResponse = DOMPurify.sanitize(asstResponse);
        let botResponse = {};

        // Keep reference to this for download handler
        const handleDownload = this.handleDownload.bind(this);

        // Step 1: Call the /show_checklist_feedback API
        let checklistFeedback = {};
        try {
          const sessionToken = document.cookie.replace(
            /(?:(?:^|.*;\s*)sessionToken\s*=\s*([^;]*).*$)|^.*$/,
            "$1"
          );
          const response = await fetch(config.SHOW_CHECKLIST_FEEDBACK, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "X-CSRF-Token": sessionToken,
            },
            body: JSON.stringify({ doc_id: document_id }),
          });

          if (!response.ok) {
            throw new Error("Failed to fetch checklist feedback");
          }

          console.log("Raw API response:", response);
          checklistFeedback = await response.json();
          console.log("Parsed checklist feedback:", checklistFeedback);
        } catch (error) {
          console.error("Error in fetching checklist feedback:", error);
        }

        const feedbackMap = checklistFeedback.reduce((acc, feedback) => {
          if (feedback.audit_steps_id) {
            acc[feedback.audit_steps_id] = {
              type: feedback.feedback_type,
              category: feedback.feedback_category,
              details: feedback.feedback_details,
              correctResponse: feedback.correct_response,
              Rating: feedback.rating,
            };
          }
          if (feedback.checklist_id) {
            acc[feedback.checklist_id] = {
              type: feedback.feedback_type,
              category: feedback.feedback_category,
              details: feedback.feedback_details,
              correctResponse: feedback.correct_response,
              Rating: feedback.rating,
            };
          }
          return acc;
        }, {});

        console.log("Feedback Map:", feedbackMap);
        
        const dynamicColumnKeys = new Set();
        json_response.checklist.forEach((chapter) => {
          chapter.checklist.forEach((item) => {
            if (item.dynamic_rows) {
              Object.keys(item.dynamic_rows).forEach((key) => dynamicColumnKeys.add(key));
            }
          });
        });

        console.log("Extracted Dynamic Column Keys:", Array.from(dynamicColumnKeys));

        const checklistRows = json_response.checklist.flatMap((chapter, chapterIndex) =>
          chapter.checklist
            .filter(
              (item) =>
                item.short_title ||
                item.text_span ||
                (Array.isArray(item.action_item) && item.action_item.length > 0) ||
                (Array.isArray(item.steps) && item.steps.length > 0)
            )
            .map((item, itemIndex) => {
              const actionId = item.unique_action_id || null;
              const stepId = item.steps_id || null;
              const feedbackChecklist = feedbackMap[actionId] || {};
              const feedbackAuditStep = feedbackMap[stepId] || {};

              const dynamicValues = {};
              if (item.dynamic_rows) {
                Object.entries(item.dynamic_rows).forEach(([key, value]) => {
                  dynamicValues[key] = value || null;
                });
              }

              return {
                id: `${chapterIndex}-${itemIndex}`,
                Chapter: chapter.chapter_name,
                Clause: item.text_span || null,
                Action: Array.isArray(item.action_item)
                  ? item.action_item.join(", ")
                  : item.action_item || "",
                Attributes_tested: item.attributes_tested || null,
                Control: item.control || null,
                Risk_Description: item.risk_description || null,
                Test_Performed: item.test_performed || null,
                Action_id: actionId,
                Step_id: stepId,
                ChecklistPoint: item.short_title,
                AuditSteps: Array.isArray(item.steps)
                  ? item.steps.join(", ")
                  : item.steps || "",
                feedback_category_checklist: feedbackChecklist.category || null,
                feedback_details_checklist: feedbackChecklist.details || null,
                feedback_category_audit: feedbackAuditStep.category || null,
                feedback_details_audit: feedbackAuditStep.details || null,
                correct_response_checklist: feedbackChecklist.correctResponse || null,
                rating_checklist: feedbackChecklist.Rating || null,
                correct_response_audit: feedbackAuditStep.correctResponse || null,
                rating_audit: feedbackAuditStep.Rating || null,
                liked: feedbackChecklist.type === "like",
                disliked: feedbackChecklist.type === "dislike",
                auditStepLiked: feedbackAuditStep.type === "like",
                auditStepDisliked: feedbackAuditStep.type === "dislike",
                ...dynamicValues,
              };
            })
        );

        const data = checklistRows;
        console.log("data", data);

        // Helper function to truncate text
        const truncateText = (text, maxLength = 150) => {
          if (!text) return '';
          return text.length > maxLength ? `${text.substring(0, maxLength)}...` : text;
        };

        // Create a React Class Component for the table
        class AuditorTable extends React.Component {
          constructor(props) {
            super(props);
            this.state = {
              expandedRows: {},
              activeMenu: null,
            };
          }

          toggleExpand = (rowId) => {
            this.setState(prevState => ({
              expandedRows: {
                ...prevState.expandedRows,
                [rowId]: !prevState.expandedRows[rowId]
              }
            }));
          }

          toggleMenu = (menuId) => {
            this.setState(prevState => ({
              activeMenu: prevState.activeMenu === menuId ? null : menuId
            }));
          }

          render() {
            const { expandedRows, activeMenu } = this.state;

            return (
              <div className="question-container" style={{ position: "relative" }}>
                <div style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  padding: "20px 24px",
                  borderBottom: "1px solid #e5e7eb",
                  background: "#f9fafb",
                }}>
                  <a
                    href={sanitizedPdfPath}
                    onClick={(e) => openPdfInMinimizedWindow(e, sanitizedPdfPath)}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{ textDecoration: 'none', color: 'inherit' }}
                  >
                    <h2 style={{ color: "#333", margin: 0 }}>{title}</h2>
                  </a>
                  {content_type === "DzAuditorUiComponent" && json_response !== null && (
                    <button
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                        padding: "8px 16px",
                        background: "#2563eb",
                        color: "white",
                        border: "none",
                        borderRadius: "6px",
                        fontSize: "14px",
                        fontWeight: "500",
                        cursor: "pointer",
                      }}
                      onClick={() => handleDownload(json_response, title, uploadType)}
                      title="Download Excel"
                    >
                      <img src="/download_checklist.png" alt="download" style={{ width: '20px', height: '20px' }} />
                      Export
                    </button>
                  )}
                </div>
                
                <div style={{ width: "100%", overflowX: "auto", maxHeight: "600px" }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '14px' }}>
                    <thead style={{ position: 'sticky', top: 0, zIndex: 10, background: '#f3f4f6' }}>
                      <tr>
                        <th style={{ width: '50px', padding: '12px 16px', textAlign: 'center', fontWeight: 600, color: '#374151', borderBottom: '2px solid #e5e7eb' }}></th>
                        <th style={{ padding: '12px 16px', textAlign: 'left', fontWeight: 600, color: '#374151', borderBottom: '2px solid #e5e7eb', minWidth: '200px' }}>Section</th>
                        {data.some((item) => item.Attributes_tested !== null) && (
                          <th style={{ padding: '12px 16px', textAlign: 'left', fontWeight: 600, color: '#374151', borderBottom: '2px solid #e5e7eb', minWidth: '300px' }}>Attributes tested</th>
                        )}
                        {data.some((item) => item.Control !== null) && (
                          <th style={{ padding: '12px 16px', textAlign: 'left', fontWeight: 600, color: '#374151', borderBottom: '2px solid #e5e7eb', minWidth: '300px' }}>Control</th>
                        )}
                        {data.some((item) => item.Risk_Description !== null) && (
                          <th style={{ padding: '12px 16px', textAlign: 'left', fontWeight: 600, color: '#374151', borderBottom: '2px solid #e5e7eb', minWidth: '300px' }}>Risk Description</th>
                        )}
                        {data.some((item) => item.Test_Performed !== null) && (
                          <th style={{ padding: '12px 16px', textAlign: 'left', fontWeight: 600, color: '#374151', borderBottom: '2px solid #e5e7eb', minWidth: '300px' }}>Test Performed</th>
                        )}
                        {data.some((item) => item.Clause !== null) && (
                          <th style={{ padding: '12px 16px', textAlign: 'left', fontWeight: 600, color: '#374151', borderBottom: '2px solid #e5e7eb', minWidth: '300px' }}>Clause/Sub Clause of Regulation</th>
                        )}
                        <th style={{ padding: '12px 16px', textAlign: 'left', fontWeight: 600, color: '#374151', borderBottom: '2px solid #e5e7eb', minWidth: '400px' }}>Recommended CHECKLIST POINT</th>
                        {!config.SAAS_DEPLOYMENT && (
                          <th style={{ padding: '12px 16px', textAlign: 'left', fontWeight: 600, color: '#374151', borderBottom: '2px solid #e5e7eb', minWidth: '400px' }}>Recommended AUDIT STEPS</th>
                        )}
                        {Array.from(dynamicColumnKeys).map((key) => (
                          <th key={key} style={{ padding: '12px 16px', textAlign: 'left', fontWeight: 600, color: '#374151', borderBottom: '2px solid #e5e7eb', minWidth: '300px' }}>
                            {key.replace(/_/g, ' ')}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {checklistRows.map((row) => {
                        const isExpanded = expandedRows[row.id];
                        
                        return (
                          <tr key={row.id} style={{ borderBottom: '1px solid #e5e7eb', background: isExpanded ? '#eff6ff' : 'white' }}>
                            {/* Expand/Collapse Column */}
                            <td style={{ padding: '16px', textAlign: 'center', verticalAlign: 'top' }}>
                              <button
                                onClick={() => this.toggleExpand(row.id)}
                                style={{
                                  background: 'none',
                                  border: 'none',
                                  cursor: 'pointer',
                                  padding: '4px',
                                  color: '#6b7280',
                                  fontSize: '16px',
                                }}
                              >
                                {isExpanded ? '▼' : '▶'}
                              </button>
                            </td>
                            
                            {/* Chapter */}
                            <td style={{ padding: '16px', verticalAlign: 'top', maxWidth: '400px' }}>
                              <div style={{ lineHeight: '1.6', wordWrap: 'break-word' }}>
                                {isExpanded ? row.Chapter : truncateText(row.Chapter)}
                              </div>
                            </td>
                            
                            {/* Conditional Columns */}
                            {data.some((item) => item.Attributes_tested !== null) && (
                              <td style={{ padding: '16px', verticalAlign: 'top', maxWidth: '400px' }}>
                                <div style={{ lineHeight: '1.6', wordWrap: 'break-word' }}>
                                  {row.Attributes_tested && (isExpanded ? row.Attributes_tested : truncateText(row.Attributes_tested))}
                                </div>
                              </td>
                            )}
                            
                            {data.some((item) => item.Control !== null) && (
                              <td style={{ padding: '16px', verticalAlign: 'top', maxWidth: '400px' }}>
                                <div style={{ lineHeight: '1.6', wordWrap: 'break-word' }}>
                                  {row.Control && (isExpanded ? row.Control : truncateText(row.Control))}
                                </div>
                              </td>
                            )}
                            
                            {data.some((item) => item.Risk_Description !== null) && (
                              <td style={{ padding: '16px', verticalAlign: 'top', maxWidth: '400px' }}>
                                <div style={{ lineHeight: '1.6', wordWrap: 'break-word' }}>
                                  {row.Risk_Description && (isExpanded ? row.Risk_Description : truncateText(row.Risk_Description))}
                                </div>
                              </td>
                            )}
                            
                            {data.some((item) => item.Test_Performed !== null) && (
                              <td style={{ padding: '16px', verticalAlign: 'top', maxWidth: '400px' }}>
                                <div style={{ lineHeight: '1.6', wordWrap: 'break-word' }}>
                                  {row.Test_Performed && (isExpanded ? row.Test_Performed : truncateText(row.Test_Performed))}
                                </div>
                              </td>
                            )}
                            
                            {data.some((item) => item.Clause !== null) && (
                              <td style={{ padding: '16px', verticalAlign: 'top', maxWidth: '400px' }}>
                                <div style={{ lineHeight: '1.6', wordWrap: 'break-word' }}>
                                  {row.Clause && (isExpanded ? row.Clause : truncateText(row.Clause))}
                                </div>
                              </td>
                            )}
                            
                            {/* Checklist Point with Feedback */}
                            <td style={{ padding: '16px', verticalAlign: 'top', maxWidth: '400px' }}>
                              {(() => {
                                const displayText = `${row.ChecklistPoint}: ${row.Action}`;
                                const menuId = `checklist-${row.id}`;
                                const isMenuActive = activeMenu === menuId;
                                
                                return (
                                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '12px' }}>
                                      <div style={{ flex: 1, lineHeight: '1.6', wordWrap: 'break-word' }}>
                                        {isExpanded ? displayText : truncateText(displayText)}
                                        {config.SAAS_DEPLOYMENT && (
                                          <AiOutlineFileText
                                            size={16}
                                            style={{ cursor: 'pointer', marginLeft: '8px', verticalAlign: 'middle' }}
                                            title="Highlight this span"
                                            onClick={() => handleChecklistClick(document_id, row.Chapter, row.Action)}
                                          />
                                        )}
                                      </div>
                                      <div style={{ position: 'relative' }}>
                                        <button
                                          onClick={() => this.toggleMenu(menuId)}
                                          style={{
                                            background: 'none',
                                            border: '1px solid #e5e7eb',
                                            cursor: 'pointer',
                                            padding: '4px 6px',
                                            color: '#6b7280',
                                            borderRadius: '4px',
                                          }}
                                        >
                                          ⋮
                                        </button>
                                        {isMenuActive && (
                                          <div style={{
                                            position: 'absolute',
                                            right: 0,
                                            top: '100%',
                                            marginTop: '4px',
                                            background: 'white',
                                            border: '1px solid #e5e7eb',
                                            borderRadius: '6px',
                                            boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
                                            minWidth: '140px',
                                            zIndex: 1000,
                                          }}>
                                            <button
                                              onClick={() => {
                                                handleFeedback1(row.Action_id, "like", displayText, "ChecklistPoint",
                                                  document_id, row.Chapter, row.feedback_category_checklist, row.feedback_details_checklist,
                                                  row.feedback_category_audit, row.feedback_details_audit, row.correct_response_checklist,
                                                  row.rating_checklist, row.correct_response_audit, row.rating_audit);
                                                this.toggleMenu(menuId);
                                              }}
                                              style={{
                                                display: 'flex', alignItems: 'center', gap: '10px', width: '100%',
                                                padding: '10px 14px', background: row.liked ? '#dbeafe' : 'none',
                                                border: 'none', cursor: 'pointer', fontSize: '14px',
                                                color: row.liked ? '#2ebdd1' : '#374151',
                                              }}
                                            >
                                              <ThumbsUp className="w-4 h-4" />
                                              <span>Like</span>
                                              {row.liked && <span style={{ marginLeft: 'auto' }}>✓</span>}
                                            </button>
                                            <button
                                              onClick={() => {
                                                handleFeedback1(row.Action_id, "dislike", displayText, "ChecklistPoint",
                                                  document_id, row.Chapter, row.feedback_category_checklist, row.feedback_details_checklist,
                                                  row.feedback_category_audit, row.feedback_details_audit, row.correct_response_checklist,
                                                  row.rating_checklist, row.correct_response_audit, row.rating_audit);
                                                this.toggleMenu(menuId);
                                              }}
                                              style={{
                                                display: 'flex', alignItems: 'center', gap: '10px', width: '100%',
                                                padding: '10px 14px', background: row.disliked ? '#fee2e2' : 'none',
                                                border: 'none', cursor: 'pointer', fontSize: '14px',
                                                color: row.disliked ? '#ef4444' : '#374151',
                                              }}
                                            >
                                              <ThumbsDown className="w-4 h-4" />
                                              <span>Dislike</span>
                                              {row.disliked && <span style={{ marginLeft: 'auto' }}>✓</span>}
                                            </button>
                                          </div>
                                        )}
                                      </div>
                                    </div>
                                    {(row.liked || row.disliked) && (
                                      <div style={{ display: 'flex', gap: '8px' }}>
                                        {row.liked && (
                                          <span style={{
                                            display: 'inline-flex', alignItems: 'center', gap: '4px',
                                            padding: '4px 8px', borderRadius: '4px', fontSize: '12px',
                                            background: '#dbeafe', color: '#2ebdd1', border: '1px solid #2ebdd1',
                                          }}>
                                            <ThumbsUp className="w-3 h-3" /> Liked
                                          </span>
                                        )}
                                        {row.disliked && (
                                          <span style={{
                                            display: 'inline-flex', alignItems: 'center', gap: '4px',
                                            padding: '4px 8px', borderRadius: '4px', fontSize: '12px',
                                            background: '#fee2e2', color: '#ef4444', border: '1px solid #ef4444',
                                          }}>
                                            <ThumbsDown className="w-3 h-3" /> Disliked
                                          </span>
                                        )}
                                      </div>
                                    )}
                                  </div>
                                );
                              })()}
                            </td>
                            
                            {/* Audit Steps with Feedback */}
                            {!config.SAAS_DEPLOYMENT && (
                              <td style={{ padding: '16px', verticalAlign: 'top', maxWidth: '400px' }}>
                                {(() => {
                                  const menuId = `audit-${row.id}`;
                                  const isMenuActive = activeMenu === menuId;
                                  
                                  return (
                                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '12px' }}>
                                        <div style={{ flex: 1, lineHeight: '1.6', wordWrap: 'break-word' }}>
                                          {isExpanded ? row.AuditSteps : truncateText(row.AuditSteps)}
                                        </div>
                                        <div style={{ position: 'relative' }}>
                                          <button
                                            onClick={() => this.toggleMenu(menuId)}
                                            style={{
                                              background: 'none',
                                              border: '1px solid #e5e7eb',
                                              cursor: 'pointer',
                                              padding: '4px 6px',
                                              color: '#6b7280',
                                              borderRadius: '4px',
                                            }}
                                          >
                                            ⋮
                                          </button>
                                          {isMenuActive && (
                                            <div style={{
                                              position: 'absolute',
                                              right: 0,
                                              top: '100%',
                                              marginTop: '4px',
                                              background: 'white',
                                              border: '1px solid #e5e7eb',
                                              borderRadius: '6px',
                                              boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
                                              minWidth: '140px',
                                              zIndex: 1000,
                                            }}>
                                              <button
                                                onClick={() => {
                                                  handleFeedback1(row.Step_id, "like", row.AuditSteps, "AuditSteps",
                                                    document_id, row.Chapter, row.feedback_category_checklist, row.feedback_details_checklist,
                                                    row.feedback_category_audit, row.feedback_details_audit, row.correct_response_checklist,
                                                    row.rating_checklist, row.correct_response_audit, row.rating_audit);
                                                  this.toggleMenu(menuId);
                                                }}
                                                style={{
                                                  display: 'flex', alignItems: 'center', gap: '10px', width: '100%',
                                                  padding: '10px 14px', background: row.auditStepLiked ? '#dbeafe' : 'none',
                                                  border: 'none', cursor: 'pointer', fontSize: '14px',
                                                  color: row.auditStepLiked ? '#2ebdd1' : '#374151',
                                                }}
                                              >
                                                <ThumbsUp className="w-4 h-4" />
                                                <span>Like</span>
                                                {row.auditStepLiked && <span style={{ marginLeft: 'auto' }}>✓</span>}
                                              </button>
                                              <button
                                                onClick={() => {
                                                  handleFeedback1(row.Step_id, "dislike", row.AuditSteps, "AuditSteps",
                                                    document_id, row.Chapter, row.feedback_category_checklist, row.feedback_details_checklist,
                                                    row.feedback_category_audit, row.feedback_details_audit, row.correct_response_checklist,
                                                    row.rating_checklist, row.correct_response_audit, row.rating_audit);
                                                  this.toggleMenu(menuId);
                                                }}
                                                style={{
                                                  display: 'flex', alignItems: 'center', gap: '10px', width: '100%',
                                                  padding: '10px 14px', background: row.auditStepDisliked ? '#fee2e2' : 'none',
                                                  border: 'none', cursor: 'pointer', fontSize: '14px',
                                                  color: row.auditStepDisliked ? '#ef4444' : '#374151',
                                                }}
                                              >
                                                <ThumbsDown className="w-4 h-4" />
                                                <span>Dislike</span>
                                                {row.auditStepDisliked && <span style={{ marginLeft: 'auto' }}>✓</span>}
                                              </button>
                                            </div>
                                          )}
                                        </div>
                                      </div>
                                      {(row.auditStepLiked || row.auditStepDisliked) && (
                                        <div style={{ display: 'flex', gap: '8px' }}>
                                          {row.auditStepLiked && (
                                            <span style={{
                                              display: 'inline-flex', alignItems: 'center', gap: '4px',
                                              padding: '4px 8px', borderRadius: '4px', fontSize: '12px',
                                              background: '#dbeafe', color: '#2ebdd1', border: '1px solid #2ebdd1',
                                            }}>
                                              <ThumbsUp className="w-3 h-3" /> Liked
                                            </span>
                                          )}
                                          {row.auditStepDisliked && (
                                            <span style={{
                                              display: 'inline-flex', alignItems: 'center', gap: '4px',
                                              padding: '4px 8px', borderRadius: '4px', fontSize: '12px',
                                              background: '#fee2e2', color: '#ef4444', border: '1px solid #ef4444',
                                            }}>
                                              <ThumbsDown className="w-3 h-3" /> Disliked
                                            </span>
                                          )}
                                        </div>
                                      )}
                                    </div>
                                  );
                                })()}
                              </td>
                            )}
                            
                            {/* Dynamic Columns */}
                            {Array.from(dynamicColumnKeys).map((key) => (
                              <td key={key} style={{ padding: '16px', verticalAlign: 'top', maxWidth: '400px' }}>
                                <div style={{ lineHeight: '1.6', wordWrap: 'break-word' }}>
                                  {row[key] && (isExpanded ? row[key] : truncateText(row[key]))}
                                </div>
                              </td>
                            ))}
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                {config.SAAS_DEPLOYMENT && (
                  <div style={{
                    padding: '12px 24px',
                    textAlign: 'center',
                    fontSize: '12px',
                    color: '#6b7280',
                    background: '#f9fafb',
                    borderTop: '1px solid #e5e7eb',
                    fontStyle: 'italic',
                  }}>
                    Output generated by GenAI models
                  </div>
                )}
              </div>
            );
          }
        }

        botResponse = {
          text: <AuditorTable />
        };
        
        setMessages((prevMessages) => [...prevMessages, botResponse]);
        setLoading(false);
      } catch (error) {
        console.error("Error in transforming search UI component:", error);
        return setBotResponse("Error: Failed to process response data.");
      }
    }
  }
  // class DzAuditorUiComponent extends DzUiComponent {
  //   constructor() {
  //     super();
  //     this.handleSubmit = this.handleSubmit.bind(this);
  //     this.toggleFormVisibility = this.toggleFormVisibility.bind(this);
  //     this.isFormVisible = false;
  //     this.selectedFeedback = {};
  //     this.showLikeForm = false;
  //     this.showDislikeForm = false;
  //     this.expandedRows = {};
  //     this.toggleRowExpansion = this.toggleRowExpansion.bind(this);

  //     // Create refs for the forms
  //     this.likeFormRef = React.createRef();
  //     this.dislikeFormRef = React.createRef();
  //   }

  //   toggleRowExpansion(rowId) {
  //     this.setState((prevState) => ({
  //       expandedRows: {
  //         ...prevState.expandedRows,
  //         [rowId]: !prevState.expandedRows[rowId], // Toggle the expansion state
  //       },
  //     }));
  //   }

  //   toggleFormVisibility = () => {
  //     this.isFormVisible = !this.isFormVisible;
  //     const formContainer = document.querySelector(".form-container");
  //     if (formContainer) {
  //       formContainer.style.display = this.isFormVisible ? "block" : "none";
  //     }
  //   };

  //   handleSubmit = async (event) => {
  //     event.preventDefault();
  //     const actionStatus = event.target.elements.actionStatus.value;
  //     const comment = event.target.elements.comment.value;
  //     if (actionStatus === "select-action" || comment.trim() === "") {
  //       window.alert("Please select action status and provide a comment.");
  //       return;
  //     }
  //     try {
  //       const sessionToken = document.cookie.replace(
  //         /(?:(?:^|.*;\s*)sessionToken\s*=\s*([^;]*).*$)|^.*$/,
  //         "$1"
  //       );
  //       const response = await fetch(config.CIRCULAR_ACTION_STATUS, {
  //         method: "POST",
  //         headers: {
  //           "Content-Type": "application/json",
  //           "X-CSRF-Token": sessionToken,
  //         },
  //         body: JSON.stringify({
  //           circular_number: this.actionCirculars.cir_num,
  //           action_status: actionStatus,
  //           comment: comment,
  //         }),
  //       });

  //       if (!response.ok) {
  //         throw new Error("Failed to insert data");
  //       }

  //       event.target.reset();
  //       const responseData = await response.json();
  //       window.alert("Your submission was successful!");
  //       this.toggleFormVisibility();
  //     } catch (error) {
  //       console.error("Error:", error);
  //     }
  //   };
  //   handleDownload = async (jsonResponse, title,uploadType) => {
  //     try {
  //       const sessionToken = document.cookie.replace(
  //         /(?:(?:^|.*;\s*)sessionToken\s*=\s*([^;]*).*$)|^.*$/,
  //         "$1"
  //       );
  //       const sanitizeFilename = (filename) => {
  //         return filename.replace(/[<>:"/\\|?*]+/g, "_").trim();
  //       };
  //       const sanitizedTitle = sanitizeFilename(title);
  //       const response = await fetch(config.DOWNLOAD_EXCEL, {
  //         method: "POST",
  //         headers: {
  //           "Content-Type": "application/json",
  //           "X-CSRF-Token": sessionToken,
  //         },
  //         body: JSON.stringify({
  //           json_output: jsonResponse,
  //           title: sanitizedTitle,
  //           upload_type : uploadType,
  //         }),
  //       });

  //       if (!response.ok) {
  //         throw new Error("Failed to download");
  //       }

  //       const blob = await response.blob();
  //       const url = window.URL.createObjectURL(blob);
  //       const link = document.createElement("a");
  //       link.href = url;
  //       link.download = `${sanitizedTitle}.xlsx`;
  //       link.click();
  //       window.URL.revokeObjectURL(url);

  //       window.alert("Download successful!");
  //     } catch (error) {
  //       console.error("Error in handleDownload:", error);
  //       window.alert("Download failed!");
  //     }
  //   };

  //   async transform(res) {
  //     try {
  //       const content = res["content"];
  //       const asstResponse = content["asstresponse"];
  //       const document_id = content["document_id"];
  //       const title = content["title"];
  //       const pdf_path = content["pdf_path"];
  //       const uploadType = content["upload_type"];
  //       const json_response = content["json_output"];
  //       const content_type = res["content_type"];
  //       const sanitizedPdfPath = DOMPurify.sanitize(pdf_path);
  //       const sanitizedasstResponse = DOMPurify.sanitize(asstResponse);
  //       let botResponse = {};


  //      // Step 1: Call the /show_checklist_feedback API
  //   let checklistFeedback = {};
  //   try {
  //     const sessionToken = document.cookie.replace(
  //       /(?:(?:^|.*;\s*)sessionToken\s*=\s*([^;]*).*$)|^.*$/,
  //       "$1"
  //     );
  //     const response = await fetch(config.SHOW_CHECKLIST_FEEDBACK, {
  //       method: "POST",
  //       headers: {
  //         "Content-Type": "application/json",
  //         "X-CSRF-Token": sessionToken,
  //       },
  //       body: JSON.stringify({ doc_id: document_id }),
  //     });
    
  //     if (!response.ok) {
  //       throw new Error("Failed to fetch checklist feedback");
  //     }
    
  //     // Console the raw response before converting to JSON
  //     console.log("Raw API response:", response);
    
  //     checklistFeedback = await response.json();
    
  //     // Console the parsed JSON response
  //     console.log("Parsed checklist feedback:", checklistFeedback);
    
  //   } catch (error) {
  //     console.error("Error in fetching checklist feedback:", error);
  //   }
  //   const rows = checklistFeedback.map((feedback) => ({
      
  //     feedback_details: feedback.feedback_details,
  //     feedback_category: feedback.feedback_category,
     
  //   }));
  //   // Console the final feedbackMap for additional debugging
  //   const feedbackMap = checklistFeedback.reduce((acc, feedback) => {
  //     if (feedback.audit_steps_id) {
  //       acc[feedback.audit_steps_id] = {
  //         type: feedback.feedback_type,
  //         category: feedback.feedback_category,
  //         details: feedback.feedback_details ,
  //         correctResponse: feedback.correct_response,
  //         Rating: feedback.rating
  //       };
  //     }
  //     if (feedback.checklist_id) {
  //       acc[feedback.checklist_id] = {
  //         type: feedback.feedback_type,
  //         category: feedback.feedback_category,
  //         details: feedback.feedback_details,
  //         correctResponse: feedback.correct_response,
  //         Rating: feedback.rating
  //       };
  //     }
  //     return acc;
  //   }, {});
    
  //   console.log("Feedback Map:", feedbackMap);
  //   const dynamicColumnKeys = new Set();
  //   json_response.checklist.forEach((chapter) => {
  //     chapter.checklist.forEach((item) => {
  //       if (item.dynamic_rows) {
  //         Object.keys(item.dynamic_rows).forEach((key) => dynamicColumnKeys.add(key));
  //       }
  //     });
  //   });
    
  //   // Log extracted dynamic column names
  //   console.log("Extracted Dynamic Column Keys:", Array.from(dynamicColumnKeys));

    
  //   const checklistRows = json_response.checklist.flatMap((chapter, chapterIndex) =>
  //     chapter.checklist
  //       .filter(
  //         (item) =>
  //           item.short_title ||
  //           item.text_span ||
  //           (Array.isArray(item.action_item) && item.action_item.length > 0) ||
  //           (Array.isArray(item.steps) && item.steps.length > 0)
  //       )
  //       .map((item, itemIndex) => {
  //         const actionId = item.unique_action_id || null;
  //         const stepId = item.steps_id || null;   
  //         const feedbackChecklist = feedbackMap[actionId] || {};
  //         const feedbackAuditStep = feedbackMap[stepId] || {};
  //         console.log("feedback checklist",feedbackChecklist)
    
  //         const dynamicValues = {};
  //         if (item.dynamic_rows) {
  //           Object.entries(item.dynamic_rows).forEach(([key, value]) => {
  //             dynamicValues[key] = value || null;
  //           });
  //         }
    
  //         return {
  //           id: `${chapterIndex}-${itemIndex}`,
  //           Chapter: chapter.chapter_name,
  //           Clause: item.text_span || null,
  //           Action: Array.isArray(item.action_item)
  //             ? item.action_item.join(", ")
  //             : item.action_item || "",
  //           Attributes_tested: item.attributes_tested|| null,
  //           Control: item.control|| null,
  //           Risk_Description: item.risk_description|| null,
  //           Test_Performed: item.test_performed|| null,
  //           Action_id: actionId,
  //           Step_id: stepId,
  //           ChecklistPoint: item.short_title,
  //           AuditSteps: Array.isArray(item.steps)
  //             ? item.steps.join(", ")
  //             : item.steps || "",
  //           feedback_category_checklist: feedbackChecklist.category || null,
  //           feedback_details_checklist: feedbackChecklist.details || null,
  //           feedback_category_audit: feedbackAuditStep.category || null,
  //           feedback_details_audit: feedbackAuditStep.details || null,
  //           correct_response_checklist: feedbackChecklist.correctResponse || null,
  //           rating_checklist: feedbackChecklist.Rating || null,
  //           correct_response_audit: feedbackAuditStep.correctResponse || null,
  //           rating_audit: feedbackAuditStep.Rating || null,
  //           liked: feedbackChecklist.type === "like",
  //           disliked: feedbackChecklist.type === "dislike",
  //           auditStepLiked: feedbackAuditStep.type === "like",
  //           auditStepDisliked: feedbackAuditStep.type === "dislike",
  //           ...dynamicValues,
  //         };
  //       })
  //   );
    
    
  //   const data = checklistRows;
  //   console.log("data", data)
  //   const visibleColumnCount = 4;
  //       const checklistColumns = [
  //         {
  //           field: "Chapter",
  //           headerName: "Section",
  //           flex: 2,
  //           minWidth: 200,
  //           renderCell: (params) => (
  //             <div
  //               title={params.value}
  //               style={{
  //                 whiteSpace: "normal",
  //                 overflowWrap: "break-word",
  //                 overflow: "hidden",
  //                 textOverflow: "ellipsis",
  //               }}
  //             >
  //               {params.value.length > 100
  //                 ? `${params.value.slice(0, 100)}...`
  //                 : params.value}
  //             </div>
  //           ),
  //         },
  //         ...(data.some((item) => item.Attributes_tested !== null)
  //         ? [
  //             {
  //               field: "Attributes_tested",
  //               headerName: "Attributes tested",
  //               flex: 3,
  //               minWidth: 300,
  //               renderCell: (params) => (
  //                 <div
  //                   title={params.value}
  //                   style={{
  //                     whiteSpace: "normal",
  //                     overflowWrap: "break-word",
  //                     overflow: "hidden",
  //                     textOverflow: "ellipsis",
  //                   }}
  //                 >
  //                   {params.value?.length > 100
  //                     ? `${params.value.slice(0, 100)}...`
  //                     : params.value}
  //                 </div>
  //               ),
  //             },
  //           ]
  //         : []),
  //       ...(data.some((item) => item.Control !== null)
  //         ? [
  //             {
  //               field: "Control",
  //               headerName: "Control",
  //               flex: 3,
  //               minWidth: 300,
  //               renderCell: (params) => (
  //                 <div
  //                   title={params.value}
  //                   style={{
  //                     whiteSpace: "normal",
  //                     overflowWrap: "break-word",
  //                     overflow: "hidden",
  //                     textOverflow: "ellipsis",
  //                   }}
  //                 >
  //                   {params.value?.length > 100
  //                     ? `${params.value.slice(0, 100)}...`
  //                     : params.value}
  //                 </div>
  //               ),
  //             },
  //           ]
  //         : []),
  //       ...(data.some((item) => item.Risk_Description !== null)
  //         ? [
  //             {
  //               field: "Risk_Description",
  //               headerName: "Risk Description",
  //               flex: 3,
  //               minWidth: 300,
  //               renderCell: (params) => (
  //                 <div
  //                   title={params.value}
  //                   style={{
  //                     whiteSpace: "normal",
  //                     overflowWrap: "break-word",
  //                     overflow: "hidden",
  //                     textOverflow: "ellipsis",
  //                   }}
  //                 >
  //                   {params.value?.length > 100
  //                     ? `${params.value.slice(0, 100)}...`
  //                     : params.value}
  //                 </div>
  //               ),
  //             },
  //           ]
  //         : []),
  //       ...(data.some((item) => item.Test_Performed !== null)
  //         ? [
  //             {
  //               field: "Test_Performed",
  //               headerName: "Test Performed",
  //               flex: 3,
  //               minWidth: 300,
  //               renderCell: (params) => (
  //                 <div
  //                   title={params.value}
  //                   style={{
  //                     whiteSpace: "normal",
  //                     overflowWrap: "break-word",
  //                     overflow: "hidden",
  //                     textOverflow: "ellipsis",
  //                   }}
  //                 >
  //                   {params.value?.length > 100
  //                     ? `${params.value.slice(0, 100)}...`
  //                     : params.value}
  //                 </div>
  //               ),
  //             },
  //           ]
  //         : []),
  //       ...(data.some((item) => item.Clause !== null)
  //         ? [
  //         {
  //           field: "Clause",
  //           headerName: "Clause/Sub Clause of Regulation",
  //           flex: 3,
  //               minWidth: 300,
  //           renderCell: (params) => (
  //             <div
  //               title={params.value}
  //               style={{
  //                 whiteSpace: "normal",
  //                 overflowWrap: "break-word",
  //                 overflow: "hidden",
  //                 textOverflow: "ellipsis",
  //               }}
  //             >
  //                   {params.value?.length > 100
  //                 ? `${params.value.slice(0, 100)}...`
  //                 : params.value}
  //             </div>
  //           ),
  //         },
  //           ]
  //         : []),

  //         {
  //           field: "ChecklistPoint",
  //           headerName: "Recommended CHECKLIST POINT",
  //           flex: 3,
  //           minWidth: 300,
  //           renderCell: (params) => {
  //                 const showIcon = config.SAAS_DEPLOYMENT;
  //             return (
  //               <div
  //                 title={`${params.row.ChecklistPoint}: ${params.row.Action}`}
  //                 // onClick={() =>
  //                 //   handleChecklistClick(document_id, params.row.Chapter, params.row.Action)
  //                 // }
  //                 style={{
  //                   cursor: "pointer",
  //                   whiteSpace: "normal",
  //                   overflowWrap: "break-word",
  //                   overflow: "hidden",
  //                   textOverflow: "ellipsis",
  //                 }}
  //               >
  //                 {`${params.row.ChecklistPoint}: ${params.row.Action}`.length > 100
  //                   ? `${params.row.ChecklistPoint.slice(0, 50)}: ${params.row.Action.slice(0, 50)}...`
  //                   : `${params.row.ChecklistPoint}: ${params.row.Action}`}
  //                 {/* existing thumbs buttons below */}
  //                  {showIcon && (
  //                 <AiOutlineFileText
  //         size={18}
  //         style={{ cursor: "pointer" }}
  //         title="Highlight this span"
  //         onClick={() =>
  //           handleChecklistClick(document_id, params.row.Chapter, params.row.Action)
  //         }
  //       />
  //          )}
  //               <div className="message-actions">
  //                 <button
  //                   className={`icon-button ${params.row.liked ? "thumbs-up-active" : ""
  //                     }`}
  //                     onClick={() =>{
  //                       params.row.liked = true;
  //                       handleFeedback1(params.row.Action_id, "like", params.value, "ChecklistPoint", document_id, params.row.Chapter, params.row.feedback_category_checklist,params.row.feedback_details_checklist,params.row.feedback_category_audit,params.row.feedback_details_audit,params.row.correct_response_checklist,params.row.rating_checklist,params.row.correct_response_audit,params.row.rating_audit)
  //                     }}
  //                 >
  //                   <ThumbsUp
  //                     className="w-4 h-4 text-gray-500 thumbs-up-icon"
  //                     fill={params.row.liked ? "#2EBDD1" : "none"}
  //                     stroke={params.row.liked ? "#2EBDD1" : "#000"}
  //                   />
  //                 </button>
  //                 <button
  //                   className={`icon-button ml-2 ${params.row.disliked ? "thumbs-down-active" : ""
  //                     }`}
  //                     onClick={() =>{
    
  //                       params.row.disliked = true; 
  //                       // params.row.liked = false; 
                        
  //                       handleFeedback1(params.row.Action_id, "dislike", params.value, "ChecklistPoint", document_id, params.row.Chapter,params.row.feedback_category_checklist,params.row.feedback_details_checklist,params.row.feedback_category_audit,params.row.feedback_details_audit,params.row.correct_response_checklist,params.row.rating_checklist,params.row.correct_response_audit,params.row.rating_audit)
  //                     }}
  //                 >
  //                   <ThumbsDown
  //                     className="w-4 h-4 text-gray-500 thumbs-down-icon"
  //                     fill={params.row.disliked ? "#2EBDD1" : "none"}
  //                     stroke={params.row.disliked ? "#2EBDD1" : "#000"}
  //                   />
  //                 </button>
  //               </div>
  //             </div>
  //           );
  //           },
  //         },
  //         ...(!config.SAAS_DEPLOYMENT
  //           ? [
  //                 {
  //                   field: "AuditSteps",
  //                   headerName: "Recommended AUDIT STEPS",
  //                   flex: 3,
  //                   minWidth: 300,
  //                   renderCell: (params) => (
  //                     <div
  //                       title={params.value}
  //                       style={{
  //                         whiteSpace: "normal",
  //                         overflowWrap: "break-word",
  //                         overflow: "hidden",
  //                         textOverflow: "ellipsis",
  //                       }}
  //                     >
  //                       {isExpanded
  //                         ? params.value
  //                         : params.value.length > 100
  //                           ? `${params.value.slice(0, 100)}...`
  //                           : params.value}
  //                       <div className="message-actions">
  //                         <button
  //                           className={`icon-button ${params.row.auditStepLiked ? "thumbs-up-active" : ""
  //                             }`}
  //                             onClick={() =>{
  //                               params.row.auditStepLiked = true; 
  //                               // params.row.auditStepDisliked = false; 
                              
  //                               handleFeedback1(params.row.Step_id, "like", params.value, "AuditSteps", document_id, params.row.Chapter,params.row.feedback_category_checklist,params.row.feedback_details_checklist,params.row.feedback_category_audit,params.row.feedback_details_audit,params.row.correct_response_checklist,params.row.rating_checklist,params.row.correct_response_audit,params.row.rating_audit)
  //                             }}
  //                         >
  //                           <ThumbsUp
  //                             className="w-4 h-4 text-gray-500 thumbs-up-icon"
  //                             fill={params.row.auditStepLiked ? "#2EBDD1" : "none"}
  //                             stroke={params.row.auditStepLiked ? "#2EBDD1" : "#000"}
  //                           />
  //                         </button>
  //                         <button
  //                           className={`icon-button ml-2 ${params.row.auditStepDisliked ? "thumbs-down-active" : ""
  //                             }`}
  //                           onClick={() =>
  //                               {
  //                                 params.row.auditStepDisliked = true; 
  //                                 // params.row.auditStepLiked = false; 
                                
  //                                 handleFeedback1(params.row.Step_id, "dislike", params.value, "AuditSteps", document_id, params.row.Chapter,params.row.feedback_category_checklist,params.row.feedback_details_checklist,params.row.feedback_category_audit,params.row.feedback_details_audit,params.row.correct_response_checklist,params.row.rating_checklist,params.row.correct_response_audit,params.row.rating_audit)
  //                               }}
  //                         >
  //                           <ThumbsDown
  //                             className="w-4 h-4 text-gray-500 thumbs-down-icon"
  //                             fill={params.row.auditStepDisliked ? "#2EBDD1" : "none"}
  //                             stroke={params.row.auditStepDisliked ? "#2EBDD1" : "#000"}
  //                           />
  //                         </button>
  //                       </div>
  //                     </div>
  //                   ),
  //                 },
  //                  ]
  //           : []),

  //          // Add dynamic columns
  // ...Array.from(dynamicColumnKeys).map((key) => ({
  //   field: key,
  //   headerName: key.replace(/_/g, " "), // Format header name
  //   flex: 3,
  //   minWidth: 300,
  //   renderCell: (params) => (
  //     <div
  //       title={params.value}
  //       style={{
  //         whiteSpace: "normal",
  //         overflowWrap: "break-word",
  //         overflow: "hidden",
  //         textOverflow: "ellipsis",
  //       }}
  //     >
  //       {params.value?.length > 100 ? `${params.value.slice(0, 100)}...` : params.value}
  //     </div>
  //   ),
  // })),
  //       ];

  //       // const getRowHeight = (params) => {
  //       //   return this.state.expandedRows[params.id] ? "auto" : 150; // Expanded or collapsed row height
  //       // };
  //       console.log("Final Columns:", checklistColumns);
  //       botResponse = {
  //         text: (
  //           <div className="question-container" style={{ position: "relative" }}>
  //             <div
  //               style={{
  //                 display: "flex",
  //                 justifyContent: "space-between",
  //                 alignItems: "center",
  //               }}
  //             >
  //               <a
  //                 href={sanitizedPdfPath}
  //                 onClick={(e) => openPdfInMinimizedWindow(e, sanitizedPdfPath)}
  //                 target="_blank"
  //                 rel="noopener noreferrer"
  //               >
  //                 <h2 style={{ color: "#333" }}>{title}</h2>
  //               </a>
  //               {content_type === "DzAuditorUiComponent" && json_response !== null && (
  //                 <div className="floating-download-btn">
  //                   <button
  //                     style={{
  //                       marginLeft: "10px",
  //                       padding: "10px",
  //                       color: "blue",
  //                       fontSize: "20px",
  //                       background: "none",
  //                       border: "none",
  //                       cursor: "pointer",
  //                     }}
  //                     onClick={() => this.handleDownload(json_response, title, uploadType)}
  //                     title="Download file"
  //                   >
  //                     <img src="/download_checklist.png" alt="download" />
  //                   </button>
  //                 </div>
  //               )}
  //             </div>
  //             <div style={{ width: "100%", overflowX: "auto" }}>
  //             <DataGrid
  //               rows={checklistRows}
  //               columns={checklistColumns}
  //               pageSize={20}
  //               disableColumnResize
  //               pagination
  //               autoHeight
  //               rowsPerPageOptions={[20, 50, 100]}
  //               getRowHeight={() => 150}
  //               components={{
  //                 Toolbar: () => (
  //                   <div style={{ padding: "10px" }}>
  //                     <GridToolbarExport />
  //                   </div>
  //                 ),
  //               }}
  //               sx={{
  //                 "& .MuiDataGrid-columnHeaders": { backgroundColor: "#f4f4f4" }, 
  //                 "& .MuiDataGrid-root": { minWidth: "1000px" }, 
  //               }}
  //             />
  //           </div>
  //           {config.SAAS_DEPLOYMENT && (
  //           <text className="perplexity">Output generated by GenAI models</text>
  //           )}
  //           </div>
  //         ),
          
  //       };
  //       setMessages((prevMessages) => [...prevMessages, botResponse]);
  //       setLoading(false);
  //     } catch (error) {
  //       console.error("Error in transforming search UI component:", error);
  //       return setBotResponse("Error: Failed to process response data.");
  //     }
  //   }
  // }


  const [selectedFiles, setSelectedFiles] = useState([]);
  const handleIconClick = () => {
    setIsPopupOpen(true);
  };

  const handleClosePopup = () => {
    setIsPopupOpen(false);
  };

  const switchToBrowseWindow = (processDocType) => {
    // Determine the correct search mode based on processDocType
    console.log("this is process doc tupe from switchtobrowse",processDocType)
    const newSearchMode = processDocType === "rcm" ? "RCM" : "DOCUMENT";
    setSearchMode(newSearchMode);
    setIsPromptMode(false);
  };
  

  useEffect(() => {
    return () => {
      if (browseTimeoutRef.current) {
        clearTimeout(browseTimeoutRef.current);
      }
      if (controllerRefBrowse.current) {
        controllerRefBrowse.current.abort();
      }
    };
  }, []);

  const pollStatus = async (taskID, processDocType = null) => {
    try {
      setIsProcessing(true);
      let isProcessing = true;
  
      // Determine refresh mode based on processDocType
      // If processDocType contains "rcm", use "RCM" mode, otherwise use "DOCUMENT" mode
      const isRCM = Array.isArray(processDocType) && processDocType.includes("rcm");
      const refreshMode = isRCM ? "RCM" : "DOCUMENT";
  
      while (isProcessing) {
        const response = await fetch(`${config.CHECK_STATUS}?task_id=${taskID}`);
        const responseData = await response.json();
  
        // 👇 Extract processing details from API response
        const processingType = responseData.processing_type; // "rcm" or "checklist"
        const rcmName = responseData.rcm_name;
        const subject = responseData.subject;
        const status = responseData.status;
  
        if (responseData.status === "complete" || status === "complete") {
          // Check if this was a batch with partial failures
          if (responseData.batch_summary && responseData.batch_summary.failed > 0) {
            const { total, succeeded, failed, message } = responseData.batch_summary;
            console.log(`Batch completed with partial failures: ${succeeded}/${total} succeeded, ${failed}/${total} failed`);
  
            toast.warning(
              message || `Batch processing completed: ${succeeded}/${total} files succeeded, ${failed}/${total} failed`,
              { autoClose: 8000 }
            );
          } else {
            // 👇 Dynamic success toast based on processing type
            if (processingType === "rcm" ) {
              toast.success(`RCM generation for ${rcmName} completed`);
            } else if (processingType === "checklist") {
              toast.success(`Checklist generation for ${subject} completed`);
            } else {
              // Fallback for single file upload or when type info is missing
              toast.success("Document processed successfully!");
            }
          }
  
          // Add delay to ensure database commits are complete
          await new Promise((resolve) => setTimeout(resolve, 1000));
  
          // Use the determined refresh mode (RCM for rcm uploads, DOCUMENT for checklist uploads)
          await handleBrowseSubmit(refreshMode);
          setIsProcessing(false);
          isProcessing = false;
        } else if (response.status === 202 || status === "processing") {
        
          // Still processing, wait and check again
          await new Promise((resolve) => setTimeout(resolve, 5000));
        } else if (response.status === 404) {
          // Task not found - likely already completed and cleaned up
          const message = responseData.content?.asstresponse || "Task completed. Please check the document list.";
          console.log(`Task ${taskID} not found (404): ${message}`);
  
          // Assume success and refresh the browse list
          toast.info(message);
          await new Promise((resolve) => setTimeout(resolve, 1000));
  
          // Use the determined refresh mode (RCM for rcm uploads, DOCUMENT for checklist uploads)
          await handleBrowseSubmit(refreshMode);
  
          setIsProcessing(false);
          isProcessing = false;
        } else if (response.status === 500 || status === "failed") {
          // 👇 Dynamic failure toast based on processing type
          let errorMessage = "Document processing failed";
          
          if (processingType === "rcm" ) {
            errorMessage = `RCM generation for ${rcmName} failed`;
          } else if (processingType === "checklist") {
            errorMessage = `Checklist generation for ${subject} failed`;
          } else if (responseData.content && responseData.content.asstresponse) {
            errorMessage = responseData.content.asstresponse;
          }
  
          console.error(`Processing failed for task ${taskID}:`, errorMessage);
  
          if (responseData.content_type) {
            const content_type = responseData["content_type"];
            const dzAuditorComponent = UIComponentFactory(content_type);
            dzAuditorComponent.transform(responseData);
          }
  
          toast.error(errorMessage);
          setIsProcessing(false);
          isProcessing = false;
        } else {
          // Unknown error
          let errorMessage = "An error occurred while processing the document";
          
          if (processingType === "rcm" && rcmName) {
            errorMessage = `RCM generation for ${rcmName} encountered an error`;
          } else if (processingType === "checklist" && subject) {
            errorMessage = `Checklist generation for ${subject} encountered an error`;
          } else if (responseData.content && responseData.content.asstresponse) {
            errorMessage = responseData.content.asstresponse;
          }
  
          console.error(`Unexpected status ${response.status} for task ${taskID}:`, errorMessage);
  
          if (responseData.content_type) {
            const content_type = responseData["content_type"];
            const dzAuditorComponent = UIComponentFactory(content_type);
            dzAuditorComponent.transform(responseData);
          }
  
          toast.error(errorMessage);
          setIsProcessing(false);
          isProcessing = false;
        }
      }
    } catch (error) {
      console.error("Error checking status:", error);
      toast.error("Network error while checking document status. Please refresh the page.");
      setIsProcessing(false);
      isProcessing = false;
    }
  };

  const handleSessionExpiry = async () => {
    if (!window.confirm("Session expired. Please log in again. Click Login to continue.")) return;
  
    const authTypeResponse = await fetch(config.LOGOUT_API, {
      method: "POST",
      credentials: "include",
    });
  
    const authData = await authTypeResponse.json();
    const authType = authData.authentication_type;
  
    let logoutUrl =
      authType === "Microsoft" ? "/microsoft/logout" :
      authType === "Google" ? "/google/logout" :
      null;
  
    if (!logoutUrl) {
      alert("Unknown login method. Please re-login.");
      return;
    }
  
    await fetch(logoutUrl, { method: "GET", credentials: "include" });
    window.location.href = "/";
  };
  
  const pollTaskStatus = async (taskID, column, circularNumber) => {
    const pollInterval = 3000; // 3 seconds
  
    while (true) {
      await new Promise(res => setTimeout(res, pollInterval));
  
      const statusResponse = await fetch(
        `${config.CHECK_STATUS}?task_id=${taskID}`
      );
  
      if (statusResponse.status === 401) {
        await handleSessionExpiry();
        revertToPending(column, circularNumber);
        return;
      }
  
      const statusBody = await statusResponse.json();
  
      const processingType = statusBody.processing_type; // "rcm" or "checklist"
    const rcmName = statusBody.rcm_name;
    const subject = statusBody.subject;
    const status = statusBody.status; // "complete", "processing", "failed"

      if (statusBody.status === "complete") {
        markComplete(column, circularNumber);
        if (processingType === "rcm") {
          toast.success(`RCM generation for ${rcmName} completed`);
        } else if (processingType === "checklist") {
          toast.success(`Checklist generation for ${subject} completed`);
        } else {
          toast.success("Generation completed!");
        }

        // Add delay to ensure database commits are complete
        await new Promise(res => setTimeout(res, 1000));

        // Refresh browse_document to show updated batch entries
        // Determine the mode based on the column type
        const refreshMode = column === "rcm_status" ? "RCM" : "DOCUMENT";
        await handleBrowseSubmit(refreshMode);
        return;
      }
  
      if (statusBody.status === "failed") {
        revertToPending(column, circularNumber);
        if (processingType === "rcm") {
          toast.error(`RCM generation for ${rcmName} failed`);
        } else if (processingType === "checklist") {
          toast.error(`Checklist generation for ${subject} failed`);
        } else {
          toast.error("Generation failed.");
        }
        return;
      }
  
      // pending / in_progress → keep polling
    }
  };
  
  
  const markComplete = (column, circularNumber) => {
    setCurrentData(prev => {
      const updated = [...prev];
      const idx = updated.findIndex(row => row.circularNumber === circularNumber);
      if (idx !== -1) {
        updated[idx] = { ...updated[idx], [column]: "Complete" };
      }
      return updated;
    });
  };
  
  const revertToPending = (column, circularNumber) => {
    setCurrentData(prev => {
      const updated = [...prev];
      const idx = updated.findIndex(row => row.circularNumber === circularNumber);
      if (idx !== -1) {
        updated[idx] = { ...updated[idx], [column]: "Pending" };
      }
      return updated;
    });
  };

  const handleFormSubmit = async (formData, processDocType) => {
    setLoading(true);
    setBrowseLoading(true);

    try {
        formData.append("selected Regulator", regulator); 

        for (var pair of formData.entries()) {
            console.log(pair[0], pair[1]);
        }

        const response = await fetch(config.UPLOAD_DOC, {
            method: "POST",
            body: formData,
        });

        const contentType = response.headers.get("content-type");
        if (!contentType || !contentType.includes("application/json")) {
            const errorText = await response.text();
            console.error("Server returned an HTML error response:", errorText);
            throw new Error("Unexpected server response. Please try again.");
        }

        const responseData = await response.json();
        const taskID = responseData.taskID;
        
        // Check if processDocType is an array and contains "rcm"
        const isRCM = Array.isArray(processDocType) && processDocType.includes("rcm");
        
        // Only switch to browse window if taskID is present in response
        if (taskID) {
          // Switch to browse window with correct tab based on processDocType
          // Pass "rcm" or "checklist" as string to switchToBrowseWindow
          switchToBrowseWindow(isRCM ? "rcm" : "checklist");
          console.log("this is process doc type from handleformsubmit",processDocType)
          const delay = (ms) => new Promise(resolve => setTimeout(resolve, ms));

          await delay(5000);
          handleBrowseSubmit3(processDocType);


          // Optimistically mark the uploaded document as "In Progress" in the UI
          // try {
          //   const submittedSubject = formData.get && formData.get("subject") ? formData.get("subject") : null;
          //   const key = submittedSubject ? `${submittedSubject}|${isRCM ? "rcm_status" : "checklist_status"}` : null;
          //   if (key) {
          //     inProgressStatusRef.current.set(key, "In Progress");
          //     flushSync(() => {
          //       setCurrentData(prev => prev.map(row => {
          //         if (row.circularNumber === submittedSubject) {
          //           return { ...row, [isRCM ? "rcm_status" : "checklist_status"]: "In Progress" };
          //         }
          //         return row;
          //       }));
          //     });
          //   }
          // } catch (err) {
          //   console.warn("Could not optimistically mark upload as in-progress:", err);
          // }
        }

        if (response.status === 202) {
            alert("Upload accepted, processing will complete soon.");
            pollStatus(taskID, processDocType);
        } else if (response.status === 200) {
            alert("Upload accepted, processing will complete soon.");
            const content_type = responseData["content_type"];
            const content = responseData["content"];
            const title = content["title"];
            const existing_regulator = content["existing_regulator"];
            const dzAuditorComponent = UIComponentFactory(content_type);
            dzAuditorComponent.transform(responseData);

            let alertMessage = `Document ${title} already exists in the database`;
            if (existing_regulator) {
                alertMessage += ` in ${existing_regulator} regulator`;
            }
            alertMessage += `. Switch to prompt window to see the results.`;

            alert(alertMessage);
            setIsPromptMode(true);
        } else if (response.status === 403) {
            toast.error("You don't have access to this regulator.");
        } else {
            const content_type = responseData["content_type"];
            const dzAuditorComponent = UIComponentFactory(content_type);
            dzAuditorComponent.transform(responseData);
            alert("Error processing data");
        }
    } catch (error) {
        console.error("Error in submission:", error);

        if (error instanceof TypeError) {
            alert("Network error. Please check your internet connection.");
        } else {
            alert(`Error submitting data: ${error.message}`);
        }
    } finally {
        setLoading(false);
        setBrowseLoading(false);
    }
};
 
  const handleFileChange = async (e) => {
    const files = e.target.files;
    setSelectedFiles([...files]);
    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
      formData.append("files", files[i]);
    }

    try {
      const response = await fetch("https://your-api-endpoint.com/upload", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error("Failed to upload files");
      }

      const result = await response.json();
    } catch (error) {
      console.error("Error uploading files:", error);
    }
  };

  const [circularNumberr, setCirNumber] = useState("");
  const [qaContextValue, setQAContext] = useState(""); 
  const [isSuperAdmin, setIsSuperAdmin] = useState(false);
  const [isAuditAdmin, setIsAuditAdmin] = useState(false);

  const [isBillingAdmin, setIsBillingAdmin] = useState(false); 

  useEffect(() => {
    const fetchDoc = async () => {
      try {
        const response = await fetch('/get_docs');
  
        if (!response.ok) {
          throw new Error(`HTTP error! Status: ${response.status}`);
        }
  
        const data = await response.json();
  
        if (!Array.isArray(data)) {
          console.error("❌ API response is not an array");
          return;
        }
  
        // Filter based on selected regulator
        const filteredDocs = data.filter(doc => doc.regulator?.toLowerCase() === regulator.toLowerCase());  
        const suggestions = filteredDocs.flatMap((doc, index) => {
          const entries = [
            doc.table_circular_number,
            doc.subject,
            doc.circular_number
          ]
            .filter(Boolean)
            .map(text => `/summary ${text}`);
  
          return entries;
        });
  
        setDocData(filteredDocs);
        setCircularSuggestions(suggestions);
      } catch (error) {
        console.error('❌ Error fetching /get_docs:', error);
      }
    };
  
    if (regulator) {
      fetchDoc();
    }
  }, [regulator]); 
  

  const [models, setModels] = useState(null);

  useEffect(() => {
    fetch('models_info', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({})
    })
      .then(response => {
        if (!response.ok) {
          throw new Error('Failed to fetch models info');
        }
        return response.json();
      })
      .then(data => {
        setModels(data.models);
        setLoading(false);
      })
      .catch(error => {
        console.error('Error fetching models info:', error);
        setLoading(false);
      });
  }, []);
  
  
  useEffect(() => {
    axios
      .get(config.RBAC_IS_SUPER_ADMIN)
      .then((response) => {
        setIsSuperAdmin(response.data.is_super_admin);
      })
      .catch((error) => {
        console.error("Error fetching super admin status:", error);
      });
  }, []);

  useEffect(() => {
    axios
      .get(config.RBAC_IS_AUDIT_ADMIN)
      .then((response) => {
        setIsAuditAdmin(response.data.is_audit_admin);
      })
      .catch((error) => {
        console.error("Error fetching super admin status:", error);
      });
  }, []);

   useEffect(() => {
    const fetchBillingAdminStatus = async () => {
      try {
        const response = await axios.get(config.IS_BILLING_ADMIN); // Replace with the correct API endpoint
        setIsBillingAdmin(response.data.is_billing_admin);
      } catch (error) {
        console.error('Error fetching billing admin status:', error);
      }
    };
  
    fetchBillingAdminStatus();
  }, []);

  const controllerRefSend = useRef(null);

const handleSendMessage = async (message = null) => {
    const originalMessage =
        typeof message === "string"
            ? message.trim()
            : String(inputText || "").trim();
    let textToSend = originalMessage;
    if (config.SAAS_DEPLOYMENT) {
    if (!textToSend.trim().startsWith("/")) {
      textToSend = `/sonarq ${textToSend}`;
    }
  }
    
    
    controllerRefSend.current = new AbortController();
    const signal = controllerRefSend.current.signal;

    try {
        const sessionToken = document.cookie.replace(
            /(?:(?:^|.*;\s*)sessionToken\s*=\s*([^;]*).*$)|^.*$/,
            "$1"
        );
  
        if (textToSend.includes("/browse")) {
            textToSend = "/compliance";
        } else if (textToSend.toLowerCase().includes("/checklist")) {
            textToSend = textToSend.replace(/\/checklist/gi, "/action");
        } else if (textToSend.toLowerCase().includes("/summary")) {
            textToSend = textToSend.replace(/\/summary/gi, "/circular");
            const parts = originalMessage.split(" ");
            if (parts.length > 1) {
                selectedCircularRef.current = parts.slice(1).join(" ").trim();
            }
        }

        setUserMessage(originalMessage);
        if (textToSend.startsWith("/comparedoc")) {
            setFileUploadVisible(true);
            setCompareButtonVisible(true);
            setUserMessage(originalMessage);
            setInputText("");
            setFile1(null);
            setFile1Name("");
            setFile2(null);
            setFile2Name("");
            setMessages((prevMessages) => [
                ...prevMessages,
                { text: originalMessage, isUser: true },
            ]);
            return;
        }

        setUserMessage(originalMessage);

        if (originalMessage !== "") {
            const userMessage = { text: originalMessage, isUser: true };
            setMessages((prevMessages) => [...prevMessages, userMessage]);
            setLoading(true);
            setInputText("");
            setSuggestionsVisible(false);

            const payload = {
                user_input: textToSend,
            };

            if (config.SAAS_DEPLOYMENT) {
                payload.domain = selectedDomains.includes("Other")
                    ? [
                        ...selectedDomains.filter((d) => d !== "Other"),
                        customDomain
                    ]
                    : selectedDomains;
            }
  
            const response = await fetch(config.RESPONSE_API, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRF-Token": sessionToken,
                },
                body: JSON.stringify(payload),
                signal,
            });
  
            if (response.ok) {
                const Response_body = await response.json();
                if (config.SAAS_DEPLOYMENT) {
                  await fetchUserTokenUsage();
                }
                const displayRegulator = regulator === "CUSTOM" ? "INTERNAL GUIDELINES" : regulator;
                const chatId = activeChatIndex >= 0 ? chatHistory[activeChatIndex]?.id : null;
                if (Response_body.command === "/comparedoc") {
                  setFileUploadVisible(true);
                  setCompareButtonVisible(true);
              
                  setMessages((prev) => [
                      ...prev,
                      { text: Response_body.message, isUser: false, command: "/comparedoc" }
                  ]);
              
                  setLastMessage({
                      question: originalMessage,
                      answer: Response_body.message
                  });
              
                  return; 
              }
              
              if (Response_body.command === "/checklist") {
                setIsPopupOpen(true); 
            
                setMessages((prev) => [
                    ...prev,
                    { text: Response_body.message, isUser: false, command: "/checklist" }
                ]);
            
                setLastMessage({
                    question: originalMessage,
                    answer: Response_body.message
                });
            
                return; 
            }


                if (Response_body.components && Array.isArray(Response_body.components)) {
  
                    const allComponents = flattenComponents(Response_body.components);
                    
                    const enrichedComponents = allComponents.map(component => ({
                        ...component,
                        Regulator: component.Regulator || displayRegulator,
                        user_question: component.user_question || originalMessage,
                    }));

                    if (chatId) {
                        const historyResponse = await fetch(config.HISTORY_API, {
                            method: "GET",
                        });

                        let chatHistoryMessages = [];
                        if (historyResponse.ok) {
                            chatHistoryMessages = await historyResponse.json();
                            setchatApiResponse((prevResponses) => [
                                ...prevResponses,
                                ...chatHistoryMessages,
                                {
                                    components: Response_body.components, 
                                    primary_component: Response_body.primary_component
                                }
                            ]);
                        } else {
                            console.error("Failed to fetch chat history");
                        }
                    } else {
                        setchatApiResponse((prevResponses) => [
                            ...prevResponses,
                            {
                                components: Response_body.components, 
                                primary_component: Response_body.primary_component
                            }
                        ]);
                    }

                    enrichedComponents.forEach(component => {
                        const Component = UIComponentFactory(component.content_type);
                        Component.transform(component);
                    });

                    const primaryOrFirstComponent = enrichedComponents.find(c => 
                        c.content_type === Response_body.primary_component
                    ) || enrichedComponents[0];
                    
                    if (primaryOrFirstComponent) {
                        setLastMessage({ 
                            question: originalMessage, 
                            answer: primaryOrFirstComponent.content 
                        });
                    }

                } else {
                    const content = Response_body["content"];
                    const content_type = Response_body["content_type"];

                    if (chatId) {
                        const historyResponse = await fetch(config.HISTORY_API, {
                            method: "GET",
                        });

                        let chatHistoryMessages = [];
                        if (historyResponse.ok) {
                            chatHistoryMessages = await historyResponse.json();
                            const newResponse = {
                                content,
                                content_type,
                                Regulator: displayRegulator,
                                user_question: originalMessage,
                            };
                            setchatApiResponse((prevResponses) => [
                                ...prevResponses,
                                ...chatHistoryMessages,
                                newResponse,
                            ]);
                        } else {
                            console.error("Failed to fetch chat history");
                        }
                    } else {
                        const newResponse = {
                            content,
                            content_type,
                            Regulator: displayRegulator,
                            user_question: originalMessage,
                        };
                        setchatApiResponse((prevResponses) => [
                            ...prevResponses,
                            newResponse,
                        ]);
                    }

                    const Component = UIComponentFactory(content_type);
                    setLastMessage({ question: originalMessage, answer: content });
                    Component.transform(Response_body);
                }
            } else if (response.status === 401) {
                setIsSavingChat(false);
                const errorResponse = await response.json();

                if (window.confirm("Session expired. Please log in again. Click OK to log out.")) {
                    setIsSavingChat(true);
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
                    setIsSavingChat(false);
                }
            } else if (response.status === 302) {
                const redirectedUrl = response.headers.get("Location");
            } else if (response.status === 403) {
                toast.error("You don’t have access to this regulator.");
            } else {
              let errorMessage = `Error: ${response.status} ${response.statusText}`;

              try {
                  const errorBody = await response.json();
                  if (errorBody.message) {
                      errorMessage = errorBody.message; 
                  }
              } catch (err) {
                  console.warn("Failed to parse error response JSON:", err);
              }
              setMessages((prevMessages) => [
                  ...prevMessages,
                  { text: errorMessage, isUser: false, isError: true },
              ]);
          
              console.error("API Error:", errorMessage);
            }
        }
    } catch (error) {
        console.error("Error:", error);
    } finally {
        setLoading(false);
    }
};

  const handleCompareDocuments1 = async (file1, file2) => {
    if (!file1 || !file2) {
      toast.error("Please upload both files to proceed!");
        return;
    }
    setComparisonResponse([]);
    setLoading(true);

    controllerRefSend.current = new AbortController();
    const signal = controllerRefSend.current.signal;

    const sessionToken = document.cookie.replace(
        /(?:(?:^|.*;\s*)sessionToken\s*=\s*([^;]*).*$)|^.*$/,
        "$1"
    );
  
    const formData = new FormData();
    formData.append("file1", file1);
    formData.append("file2", file2);
    formData.append("user_input", "/comparedoc");  
  
    try {
        const response = await fetch(config.RESPONSE_API, {
            method: "POST",
            headers: {
                "X-CSRF-Token": sessionToken,
            },
            body: formData,
            signal,
        });
  
        if (response.ok) {
            const Response_body = await response.json();

            if (Response_body.taskID) {
                toast.info(Response_body.message);
                pollComparisonStatus(Response_body.taskID);
            } else {
                const content = Response_body["content"];
                const comparisonResult = content.comparison_result_sections;
                const userQuestion = `${userMessage} (File 1: ${file1Name}, File 2: ${file2Name})`;

                setComparisonResponse(comparisonResult);

                const content_type = Response_body["content_type"];
                const displayRegulator = regulator === "CUSTOM" ? "INTERNAL GUIDELINES" : regulator;
                const Component = UIComponentFactory(content_type);
                Component.transform(Response_body);

                const newResponse = {
                    content,
                    content_type,
                    Regulator: displayRegulator,
                    user_question: userQuestion,
                };

                setchatApiResponse((prevResponses) => [...prevResponses, newResponse]);
            }
        } else if (response.status === 401) {
          setIsSavingChat(false);
          const errorResponse = await response.json();

          if (window.confirm("Session expired. Please log in again. Click OK to log out.")) {
              setIsSavingChat(true);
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
              setIsSavingChat(false);
          }
        } 
        else if (response.status === 403) {
            toast.error("You don’t have access to this regulator.");
        }else {
            console.error("Failed to compare documents:", response.statusText);
        }
    } catch (error) {
        console.error("Error comparing documents:", error);
    } finally {
        setLoading(false);
    }
};


const pollComparisonStatus = (taskID) => {
  let statusInterval; 

  const checkStatus = async () => {
      try {
          const response = await fetch(config.COMPAREDOC_CHECK_STATUS_API, {
              method: "POST",
              headers: {
                  "Content-Type": "application/json",
              },
              body: JSON.stringify({ taskID }),
          });

          if (response.ok) {
              const result = await response.json();

              if (result.content?.asstresponse === "Document comparison completed") {
                  toast.success(result.content.asstresponse);
                  clearInterval(statusInterval); 
                  return; 
              }
          } else {
              toast.error("Document comparison failed!");
              clearInterval(statusInterval); 
          }
      } catch (error) {
          toast.error("Error checking comparison status!");
          console.error("Error checking comparison status:", error);
          clearInterval(statusInterval); 
      }
  };

  statusInterval = setInterval(checkStatus, 10000); 
  checkStatus(); 
};




const handleCompareDocuments = async (doc1Id, doc2Id) => {
  if (!doc1Id || !doc2Id) {
      alert("Missing document IDs. Cannot proceed.");
      return;
  }

  setComparisonResponse([]);
  setLoading(true);

  controllerRefSend.current = new AbortController();
  const signal = controllerRefSend.current.signal;

  const sessionToken = document.cookie.replace(
      /(?:(?:^|.*;\s*)sessionToken\s*=\s*([^;]*).*$)|^.*$/,
      "$1"
  );

  const payload = {
      doc1_id: doc1Id,
      doc2_id: doc2Id,
      user_input: userMessage,
  };

  try {
      const response = await fetch(config.COMPAREDOC_RESULT, { 
          method: "POST",
          headers: {
              "Content-Type": "application/json",
              "X-CSRF-Token": sessionToken,
          },
          body: JSON.stringify(payload),
          signal,
      });

      if (response.ok) {
          const Response_body = await response.json();
          const content = Response_body["content"];
          const comparisonResult = content.comparison_result_sections;
          const userQuestion = `${userMessage} (Doc1 ID: ${doc1Id}, Doc2 ID: ${doc2Id})`;

          setComparisonResponse(comparisonResult);
          const doc1Name = `${content?. doc_1_name}`;
          const doc2Name = `${content?. doc_2_name}`;
          console.log(doc1Name);
          console.log(doc2Name)
          setFile1Name(doc1Name);
          setFile2Name(doc2Name);
          const content_type = Response_body["content_type"];
          const displayRegulator = regulator === "CUSTOM" ? "INTERNAL GUIDELINES" : regulator;
          const Component = UIComponentFactory(content_type);
          Component.transform(Response_body);

          const newResponse = {
              content,
              content_type,
              Regulator: displayRegulator,
              user_question: userQuestion,
          };

          setchatApiResponse((prevResponses) => [...prevResponses, newResponse]);

      } else {
          console.error("Failed to compare documents:", response.statusText);
      }
  } catch (error) {
      console.error("Error comparing documents:", error);
  } finally {
      setLoading(false);
  }
};
  
    useEffect(() => {
  }, [chatApiResponse]);

  useEffect(() => {
  }, [ContentType]);

  function UIComponentFactory(content_type) {
    setContentType(content_type)
    switch (content_type) {
      case "DzTableUiComponent":
        return new DzTableUiComponent();
        break;
      case "DzReferencesUiComponent":
        return new DzReferencesUiComponent();
        break;
      case "DzActionUiComponent":
        return new DzActionUiComponent();
        break;
      case "DzChangesUiComponent":
        return new DzChangesUiComponent();
        break;
      case "DzCircularUiComponent":
        return new DzCircularUiComponent();
        break;
      case "DzTextUiComponent":
        return new DzTextUiComponent();
        break;
      case "DzAuditorUiComponent":
        return new DzAuditorUiComponent();
        break;
      case "DzCompareUiComponent":
        return new DzCompareUiComponent();
        break;
      case "DzSonarUiComponent":
        return new DzSonarUiComponent();
        break;
      case "DzRCMUiComponent":
        return new DzRcmUiComponent();
        break;  
      default:
        return new DzSearchUiComponent();
        break;
    }
  }

  class DzRcmUiComponent extends DzUiComponent {
    constructor() {
      super();
      this.transform = this.transform.bind(this);
    }
  
    async transform(component) {
      try {
        const rcmData = component.content?.rcm;
  
        if (!rcmData) {
          console.error("RCM data missing in response");
          return;
        }
  
        // Push RCM UI into chat
        setMessages(prev => [
          ...prev,
          {
            text: <RcmTablePage rcm={rcmData} title={component.content?.title} />,
            isUser: false,
            command: "/rcm",
          },
        ]);
  
        // ❌ REMOVE setState (DzUiComponent does not support it)
        // this.setState({ rcmData });
  
      } catch (err) {
        console.error("DzRCMUiComponent transform error:", err);
      }
    }
  
    // Render not really used, but keep for consistency
    render() {
      return <></>; // does nothing
    }
  }

  const [pdfUrl, setPdfUrl] = useState(null);

  const openPdfViewer = (e, pdfUrl) => {
    e.preventDefault();
    setPdfUrl(pdfUrl);
  };

  const closePdfViewer = () => {
    setPdfUrl(null);
  };

  const openPdfInMinimizedWindow2 = (pdfUrl) => {
    const screenWidth = window.screen.availWidth;
    const screenHeight = window.screen.availHeight;

    const windowWidthPercentage = 60;
    const windowHeightPercentage = 60;

    const windowWidth = (screenWidth * windowWidthPercentage) / 100;
    const windowHeight = (screenHeight * windowHeightPercentage) / 100;

    const topPosition = screenHeight / 2 - windowHeight / 2;
    const leftPosition = screenWidth / 2 - windowWidth / 2;

    const newWindow = window.open(
      pdfUrl,
      "_blank",
      `width=${windowWidth}, height=${windowHeight}, top=${topPosition}, left=${leftPosition}`
    );

    if (newWindow) {
      newWindow.focus();
    }
  };

  const openPdfInMinimizedWindow = (e, pdfUrl) => {
    e.preventDefault();

    const screenWidth = window.screen.availWidth;
    const screenHeight = window.screen.availHeight;

    const windowWidthPercentage = 60;
    const windowHeightPercentage = 60;

    const windowWidth = (screenWidth * windowWidthPercentage) / 100;
    const windowHeight = (screenHeight * windowHeightPercentage) / 100;

    const topPosition = screenHeight / 2 - windowHeight / 2;
    const leftPosition = screenWidth / 2 - windowWidth / 2;

    const newWindow = window.open(
      pdfUrl,
      "_blank",
      `width=${windowWidth}, height=${windowHeight}, top=${topPosition}, left=${leftPosition}`
    );

    if (newWindow) {
      newWindow.focus();
    }
  };

  const parseDate = (dateString) => {
    if (dateString.includes("-")) {
      const [day, month, year] = dateString.split("-");
      return new Date(
        `${year}-${month.padStart(2, "0")}-${day.padStart(2, "0")}`
      );
    } else {
      return parseInt(dateString);
    }
  };
  const handleCircularClick2 = (Pdf_url) => {
    openPdfInMinimizedWindow2(Pdf_url);
  };

  const handleCircularClick = (event, circularName, circularDate) => {
    event.preventDefault();

    fetch(config.UPDATE_SESSION, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ circularName, circularDate }),
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error(`HTTP error! Status: ${response.status}`);
        }
        return response.json();
      })
      .then((data) => {})
      .catch((error) => {
        console.error("There was a problem with your fetch operation:", error);
      });
  };

  const determineGroup = (doc) => {
    const label = doc.Nodelabel[0];

    if (label.toLowerCase().includes("circular")) {
      return "group3";
    } else if (label.toLowerCase().includes("notification")) {
      return "group3";
    } else if (label.toLowerCase().includes("act")) {
      return "group2";
    } else if (label.toLowerCase().includes("direction")) {
      return "group1";
    } else {
      return "group0";
    }
  };

  const Graph = ({ jsonData, title, sendMessage }) => {
    const graphRef = useRef(null);

    useEffect(() => {
      const menu = document.querySelector(".custom-menu");
      const transformData = (data) => {
        const nodes = [];
        const edges = [];
        if (data.circular && data.circular.length > 0) {
          nodes.push({
            id: data.circular[0].name,
            label: data.circular[0].name,
            title: `${data.circular[0].CurrSubject} - Date: ${data.circular[0].date}`,
            norm: data.circular[0].norm_name,
            date: data.circular[0].date,
            pdf_url: data.circular[0].path,
            pdf_id: data.circular[0].pdf_id,
            group: "group3",
            shape: "dot",
            font: {
              color: "black",
            },
            physics: false,
          });
          let nodeid = 0;
          data.referredDocuments.forEach((doc, index) => {
            const groupId = determineGroup(doc);
            const uniqueId = doc.name + nodeid++;
            nodes.push({
              id: uniqueId,
              docid: doc.name,
              label: doc.name,
              norm: doc.norm_name,
              date: doc.date,
              pdf_url: doc.path,
              pdf_id: doc.pdf_id,
              title: `${doc.ReferredSubject} - Date: ${doc.date}`,
              shape: "box",
              group: groupId,
              margin: 20,
              fixedsize: true,
            });

            let edge = {
              from: data.circular[0].name,
              to: uniqueId,
              label: data.relationship,
            };

            if (data.relationship === "refers to") {
              edge.title = doc.explanation;
            }

            edges.push(edge);
          });
        }

        return { nodes: new DataSet(nodes), edges: new DataSet(edges) };
      };

      const { nodes, edges } = transformData(jsonData);
      const data = { nodes, edges };
      const options = {
        groups: {
          group1: {
            color: { background: "#ef898e", border: "black" },
          },
          group2: {
            color: { background: "#80f5a0", border: "black" },
          },
          group3: {
            color: { background: "#8ed8f3", border: "black" },
          },
          group0: {
            color: { background: "#FFFFED", border: "black" },
          },
        },
        nodes: {
          font: {
            color: "black",
            face: "Roboto",
          },
          size: 40,
          borderWidth: 2,
          shadow: true,
          shapeProperties: {
            useBorderWithImage: true,
          },
        },
        edges: {
          width: 2,
          shadow: true,
          color: {
            color: "#848484",
            highlight: "#848484",
            hover: "#848484",
          },
          font: {
            face: "Roboto",
          },
          arrows: {
            to: { enabled: true, scaleFactor: 1, type: "arrow" },
          },
        },
        layout: {
          improvedLayout: true,
          hierarchical: {
            enabled: false,
          },
        },
        physics: {
          barnesHut: {
            gravitationalConstant: -50000,
            centralGravity: 0,
            springLength: 200,
          },
          maxVelocity: 10,
          minVelocity: 0,
          wind: {
            x: 0,
            y: 0,
          },
        },
        interaction: {
          hover: true,
          tooltipDelay: 200,
          hoverConnectedEdges: true,
        },
      };

      const network = new Network(graphRef.current, data, options);
      network.stabilize();

      network.on("hoverEdge", function (params) {
        var edgeId = params.edge;
        var edgeData = network.body.edges[edgeId];
        if (edgeData.options.label === "makes changes to") {
          network.canvas.body.container.style.cursor = "pointer";
        }
      });
      network.on("blurEdge", function () {
        network.canvas.body.container.style.cursor = "default";
      });

      network.on("click", function (params) {
        if (params.nodes.length > 0) {
          const nodeId = params.nodes[0];
          const pdf_open = nodes.get(nodeId).pdf_url;
          handleNodeClick(pdf_open);
        } else if (params.edges.length > 0) {
          var edgeId = params.edges[0];
          var edge = network.body.edges[edgeId];
          var edgeLabel = edge.options.label;
          if (edgeLabel === "makes changes to") {
            var startNodeId = edge.from;
            var endNodeId = edge.to;
            var startNode = network.body.data.nodes.get(startNodeId.id);
            var endNode = network.body.data.nodes.get(endNodeId.id);
            // var data = {
            //   startNode: startNode.norm,
            //   startNodeDate: startNode.date,
            //   endNode: endNode.norm,
            //   endNodeDate: endNode.date
            // };
            var data = {
              startNode: startNode.pdf_id,
              endNode: endNode.pdf_id,
            };
            fetch("/explanation", {
              method: "POST",
              headers: {
                "Content-Type": "application/json",
              },
              body: JSON.stringify(data),
            })
              .then((response) => response.json())
              .then((data) => {
                setModalData(data);
                setModalOpen(true);
              })
              .catch((error) => {
                console.error("Error:", error);
              });
          }
        }
      });

      network.on("oncontext", function (params) {
        params.event.preventDefault();
        const nodeId = network.getNodeAt(params.pointer.DOM);
        const docid = nodes.get(nodeId).norm;
        const nodeDate = nodes.get(nodeId).date;
        if (nodeId) {
          handleCircularClick(params.event, docid, nodeDate);
          menu.style.display = "block";
          const x = params.event.clientX;
          const y = params.event.clientY;
          menu.style.top = `${y}px`;
          menu.style.left = `${x}px`;
        }
      });

      document
        .getElementById("menu-option1")
        .addEventListener("click", function () {
          setInputText("/references");
          menu.style.display = "none";
        });

      document
        .getElementById("menu-option2")
        .addEventListener("click", function () {
          setInputText("/changes");
          menu.style.display = "none";
        });

      document
        .getElementById("menu-option4")
        .addEventListener("click", function () {
          setInputText("/action");
          menu.style.display = "none";
        });

      document.addEventListener("click", function (event) {
        if (event.target.closest(".custom-menu") === null) {
          menu.style.display = "none";
        }
      });
    }, [jsonData, title, sendMessage]);

    return (
      <div
        style={{
          display: "flex",
          justifyContent: "center",
          flexDirection: "column",
          alignItems: "flex-start",
          height: "100%",
          width: "98%",
          transform: "none",
          transition: "none",
          overflow: "hidden",
        }}
      >
        {title && <h2 style={{ marginBottom: "20px" }}>{title}</h2>}
        <div
          ref={graphRef}
          style={{ width: "100%", height: "600px", paddingBottom: "20px" }}
        />
        <div class="custom-menu">
          <p id="menu-option1">/references</p>
          <p id="menu-option2">/changes</p>
          <p id="menu-option4">/action</p>
        </div>
        <div
          style={{
            backgroundColor: "#ffffff",
            padding: "10px",
            paddingTop: "0px",
            borderRadius: "5px",
            boxShadow: "0 0 5px rgba(0, 0, 0, 0.3)",
            marginBottom: "20px",
            marginLeft: "20px",
            alignSelf: "flex-start",
          }}
        >
          <h3>Legend</h3>
          <div style={{ display: "flex", flexDirection: "column" }}>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                marginBottom: "5px",
              }}
            >
              <div
                style={{
                  width: "20px",
                  height: "20px",
                  backgroundColor: "#8ed8f3",
                  border: "1px solid black",
                  marginRight: "5px",
                }}
              ></div>
              <span>Circular</span>
            </div>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                marginBottom: "5px",
              }}
            >
              <div
                style={{
                  width: "20px",
                  height: "20px",
                  backgroundColor: "#80f5a0",
                  border: "1px solid black",
                  marginRight: "5px",
                }}
              ></div>
              <span>Act</span>
            </div>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                marginBottom: "5px",
              }}
            >
              <div
                style={{
                  width: "20px",
                  height: "20px",
                  backgroundColor: "#ef898e",
                  border: "1px solid black",
                  marginRight: "5px",
                }}
              ></div>
              <span>Master Direction</span>
            </div>
            <div style={{ display: "flex", alignItems: "center" }}>
              <div
                style={{
                  width: "20px",
                  height: "20px",
                  backgroundColor: "#FFFFED",
                  border: "1px solid black",
                  marginRight: "5px",
                }}
              ></div>
              <span>Other Notifications</span>
            </div>
          </div>
        </div>
      </div>
    );
  };

  const handleNodeClick = (pdf_url) => {
    if (pdf_url) {
      openPdfInMinimizedWindow2(pdf_url);
    }
  };

  useEffect(() => {
    const autoclickElement = document.getElementById("autoclick");
    if (autoclickElement) {
      autoclickElement.click();
    }
  }, []);

  const mouseClickEvents = ["mousedown", "click", "mouseup"];
  function simulateMouseClick(element) {
    mouseClickEvents.forEach((mouseEventType) =>
      element.dispatchEvent(
        new MouseEvent(mouseEventType, {
          view: window,
          bubbles: true,
          cancelable: true,
          buttons: 1,
        })
      )
    );
  }

  function convertToDot(data) {
    let dot = `digraph G {
      node [shape=rectangle, color="#F0F8FF", fontname="Helvetica"];
      edge [color="#A9A9A9", fontname="Helvetica"];
      "${
        data.circular[0].name
      }" [label=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0"><TR><TD HREF="file:/home/ubuntu/pdf/0.pdf">${
      data.circular[0].name
    }</TD></TR></TABLE>>, style=filled, color=lightblue, tooltip="${
      data.circular[0].CurrSubject + " - Date: " + data.circular[0].date
    }"];\n`;

    for (let doc of data.referredDocuments) {
      dot += `    "${
        doc.document
      }" [label=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0"><TR><TD HREF="www.google.com">${
        doc.document
      }</TD></TR></TABLE>>, tooltip="${
        doc.ReferredSubject + " - Date: " + doc.date
      }", style=filled] \n`;
      dot += `    "${data.circular[0].name}" -> "${doc.document}" [label="${data.relationship}", labeltooltip="${doc.specificPart}", headtooltip="${doc.explanation}"]\n`;
    }

    dot += "}";
    return dot;
  }

  function setBotResponse(content, isGraph = false) {
    return {
      text: (
        <div
          style={{
            border: "1px solid #ddd",
            borderRadius: "4px",
            overflow: "hidden",
            boxShadow: "0 2px 4px rgba(0,0,0,0.1)",
            maxWidth: "90vw",
            width: "100%",
            margin: "20px auto",
            padding: "10px",
            backgroundColor: "#fff",
          }}
        >
          {content}
        </div>
      ),
      isGraph: isGraph,
    };
  }

  const handleInputKeyDown = (event) => {
    if (event.key === "Enter") {
      if (suggestionsVisible && selectedSuggestionIndex !== -1) {
        event.preventDefault();
        handleSuggestionClick(suggestions[selectedSuggestionIndex]);
        setSuggestionsVisible(false);
        setSelectedSuggestionIndex(-1);
      } else {
        handleSendMessage();
      }
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setSelectedSuggestionIndex((prevIndex) => Math.max(0, prevIndex - 1));
    } else if (event.key === "ArrowDown") {
      event.preventDefault();
      setSelectedSuggestionIndex((prevIndex) =>
        Math.min(suggestions.length - 1, prevIndex + 1)
      );
    }
  };
  const [isSavingChat, setIsSavingChat] = useState(false);


const formatChatApiResponseForSaving = (chatApiResponse) => {
  // Handle null or undefined
  if (!chatApiResponse) {
    return null;
  }

  // Handle string responses
  if (typeof chatApiResponse === 'string') {
    return chatApiResponse;
  }

  // Handle array responses
  if (Array.isArray(chatApiResponse)) {
    if (chatApiResponse.length === 0) {
      return [];
    } else if (chatApiResponse.length === 1) {
      // Single component - return the component directly
      return chatApiResponse[0];
    } else {
      // Multiple components - wrap in MultipleUIComponentResponse format
      return {
        components: chatApiResponse,
        primary_component: chatApiResponse[0]?.content_type || null
      };
    }
  }

  // Handle object responses
  if (typeof chatApiResponse === 'object') {
    // Check if it already has the MultipleUIComponentResponse structure
    if (chatApiResponse.components && Array.isArray(chatApiResponse.components)) {
      return chatApiResponse; // Already in correct format
    }

    // Check if it's a single UI component
    if (chatApiResponse.content_type) {
      return chatApiResponse; // Single component
    }

    // Generic object - return as is
    return chatApiResponse;
  }

  // Fallback - return as is
  return chatApiResponse;
};


const handleNewChat = async () => {
  setFileUploadVisible(false)
  try {
    if (messages.length > 0) {
      setIsSavingChat(true);
      const sanitizedMessages = messages.map((message) => ({
        text: message.text,
        isUser: message.isUser,
        contentType: message.contentType || null,
        additionalInfo: message.additionalInfo || null,
      }));

      console.log("Before fetching chatApiResponse:", chatApiResponse);

      let effectiveChatApiResponse = chatApiResponse;
      if (!chatApiResponse || chatApiResponse.length === 0) {
        try {
          const historyResponse = await fetch(config.HISTORY_API, {
            method: "GET",
            headers: {
              "Content-Type": "application/json",
            },
          });

          if (historyResponse.ok) {
            const chatHistoryResponse = await historyResponse.json();
            effectiveChatApiResponse = chatHistoryResponse; 
            console.log("Fetched chat history:", chatHistoryResponse);
          } else {
            console.error("Failed to fetch chat history.");
            setIsSavingChat(false);
            return;
          }
        } catch (historyError) {
          console.error("Error fetching chat history:", historyError);
          setIsSavingChat(false);
          return;
        }
      }

      console.log("Effective chatApiResponse:", effectiveChatApiResponse);

      // ✅ COMPREHENSIVE: Format payload based on all possible scenarios
      const formattedChatApiResponse = formatChatApiResponseForSaving(effectiveChatApiResponse);

      let saveChatResponse = null;

      if (activeChatIndex !== null) {
        if (
          Number.isInteger(activeChatIndex) &&
          activeChatIndex >= 0 &&
          activeChatIndex < chatHistory.length
        ) {
          const chatAtIndex = chatHistory[activeChatIndex];

          saveChatResponse = await fetch(config.SAVE_CHAT_API, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
            },
            body: JSON.stringify({
              chatId: chatAtIndex.id,
              chatName: chatAtIndex.name,
              chatApiResponse: formattedChatApiResponse, 
            }),
          });
        } else {
          throw new Error("Invalid active chat index.");
        }
      } else {
        const firstUserMessage = messages.find((message) => message.isUser);
        const chatName = firstUserMessage ? firstUserMessage.text : "New Chat";

        saveChatResponse = await fetch(config.SAVE_CHAT_API, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            chatName: chatName,
            chatApiResponse: formattedChatApiResponse, 
          }),
        });
        setChatHistory([{ name: chatName }, ...chatHistory]);
      }

      if (saveChatResponse && saveChatResponse.ok) {
        const savedChatData = await saveChatResponse.json();
        await fetch(`${config.GET_CHATNAMES}?chatId=${savedChatData.chatId}`, {
          method: "GET",
          headers: {
            "Content-Type": "application/json",
          },
        });
        alert("Chat saved successfully!");
        window.location.reload();
      } else {
        const errorText = saveChatResponse
          ? await saveChatResponse.text()
          : "Unknown error";
        console.error("Error in save_chat:", errorText);
      }
      setIsSavingChat(false);
      setResponseData(null);
      setMessages([]);
      setchatApiResponse([]); 
      setChatPlaceholder(placeholderText());
    } else {
      setMessages([]);
      setResponseData(null);
      setchatApiResponse([]); 
      setActiveChatIndex(null);
      setChatPlaceholder(placeholderText());
    }
  } catch (error) {
    setIsSavingChat(false);
    console.error("Error in handleNewChat:", error);
  }
};

  useEffect(() => {
    const apiUrl = config.GET_CHATNAMES;
    fetch(apiUrl)
      .then((response) => response.json())
      .then((data) => {
        if (Array.isArray(data.chats)) {
          setChatHistory(data.chats);
        } else {
          console.error("Invalid data format received from the API");
        }
      })
      .catch((error) => {
        console.error("Error fetching chat names:", error);
      });
  }, []);

  
// Utility function to flatten nested components
const flattenComponents = (components) => {
    const flattened = [];
    
    components.forEach((component, index) => {
        // Check if this component has nested components
        if (component.components && Array.isArray(component.components)) {
            // Recursively flatten nested components
            const nestedComponents = flattenComponents(component.components);
            flattened.push(...nestedComponents);
        } else {
            // This is a direct component
            flattened.push(component);
        }
    });
    
    return flattened;
};

// Updated handleChatHistoryClick function
const handleChatHistoryClick = async (index) => {
    setActiveChatIndex(index);
    setFileUploadVisible(false);
    setResponseData([]);
    setMessages([]);
    sethistoryLoading(true);
    setchatApiResponse([]);
    let shouldCallRegulatorFetch = false;
    
    if (index >= 0 && index < chatHistory.length) {
        const selectedChat = chatHistory[index];
        const chatId = selectedChat.id;
        const chatName = selectedChat.name;

        try {
            const response = await fetch(config.GET_CHATNAMES_API, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ chatId, chatName }),
            });

            if (response.ok) {
                const secondApiResponse = await fetch(config.HISTORY_API, {
                    method: "GET",
                });

                if (secondApiResponse.ok) {
                    const responseData = await secondApiResponse.json();

                    if (!responseData || responseData.length === 0) {
                        console.log("No chat history available.");
                        setResponseData([
                            {
                                isUser: true,
                                text: chatName,
                            },
                            {
                                isSystemMessage: true,
                                text: "Chat history is not present for the selected chat.",
                            },
                        ]);
                    } else {
                        const newregulators = [];
                        const transformedData = [];
                        const processedUserQuestions = new Set(); // To track user questions

                        // Process each response item
                        responseData.forEach((responseItem, responseIndex) => {
                            let componentsToProcess = [];

                            // Check if the response has the new structure with components
                            if (responseItem.components && Array.isArray(responseItem.components)) {
                                // Flatten nested components
                                componentsToProcess = flattenComponents(responseItem.components);
                            } else {
                                // Handle legacy structure (single component)
                                componentsToProcess = [responseItem];
                            }

                            // Process all components
                            componentsToProcess.forEach((component, componentIndex) => {
                                const { content, content_type, Regulator, user_question } = component;
                                
                                if (Regulator) newregulators.push(Regulator);
                                
                                // Add user message only once per unique question
                                if (user_question && !processedUserQuestions.has(user_question)) {
                                    setMessages((prevMessages) => [
                                        ...prevMessages,
                                        {
                                            text: user_question,
                                            isUser: true,
                                        },
                                    ]);
                                    processedUserQuestions.add(user_question);
                                }
                                
                                const Component = UIComponentFactory(content_type);
                                const transformedContent = Component.transform(component);

                                if (content_type === "DzCircularUiComponent") {
                                    shouldCallRegulatorFetch = true;
                                }

                                transformedData.push({
                                    content,
                                    content_type,
                                    Regulator,
                                    user_question,
                                    transformedContent,
                                    isComponent: true,
                                    componentIndex,
                                    responseIndex,
                                    primaryComponent: responseItem.primary_component
                                });
                            });
                        });

                        const uniqueRegulators = [...new Set(newregulators)];
                        setSelectedRegulator(uniqueRegulators);

                        setTimeout(() => {
                            console.log("Selected Regulators (state):", uniqueRegulators);
                        }, 0);

                        setResponseData([
                            {
                                isUser: true,
                                text: chatName,
                            },
                            ...transformedData.map((item) => ({
                                content: item.content,
                                regulator: item.Regulator,
                                user_question: item.user_question,
                                content_type: item.content_type,
                                transformedContent: item.transformedContent,
                                isComponent: item.isComponent,
                                componentIndex: item.componentIndex,
                                responseIndex: item.responseIndex,
                                primaryComponent: item.primaryComponent
                            })),
                        ]);
                        
                        await RegulatorfetchTopics(uniqueRegulators);
                    }
                } else {
                    console.error("Error fetching response from the second API.");
                }
            } else {
                console.error("Error sending chat name to the first API.");
            }
        } catch (error) {
            console.error("Error handling chat history click:", error);
        } finally {
            sethistoryLoading(false);
        }
    }
};

  useEffect(() => {
    console.log("selectedRegulator after state update:", selectedRegulator);
}, [selectedRegulator]);
 
  const handleDeleteChat = async (index, event) => {
    event.stopPropagation();
    const updatedHistory = [...chatHistory];
    const chatToDelete = updatedHistory[index];
    updatedHistory.splice(index, 1);
    setChatHistory(updatedHistory);

    if (activeChatIndex === index) {
      setMessages([]);
      setActiveChatIndex(null);
      setResponseData([]);
      setChatPlaceholder(placeholderText());
    }

    try {
      const deleteChatResponse = await fetch(config.DELETE_API, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          chatname: chatToDelete.name,
          chatid: chatToDelete.id,
        }),
      });
    } catch (error) {
      console.error("Error deleting chat:", error);
    }
  };
  const openPdfInMinimizedWindow3 = (htmlContent) => {
    const screenWidth = window.screen.availWidth;
    const screenHeight = window.screen.availHeight;

    const windowWidthPercentage = 60;
    const windowHeightPercentage = 60;

    const windowWidth = (screenWidth * windowWidthPercentage) / 100;
    const windowHeight = (screenHeight * windowHeightPercentage) / 100;

    const topPosition = screenHeight / 2 - windowHeight / 2;
    const leftPosition = screenWidth / 2 - windowWidth / 2;

    const newWindow = window.open(
      "",
      "_blank",
      `width=${windowWidth}, height=${windowHeight}, top=${topPosition}, left=${leftPosition}`
    );

    // if (newWindow) {
    //   newWindow.focus();
    //   newWindow.document.write(htmlContent);
    //   newWindow.document.close();
    // }
    if (newWindow) {
      newWindow.focus();
      const sanitizedHtmlContent = DOMPurify.sanitize(htmlContent);

      newWindow.document.write(sanitizedHtmlContent);
      // newWindow.document.write(htmlContent);
      newWindow.document.close();
    }
  };

  const handleUserOptionClick = async (option) => {
    switch (option) {
      case "Logout":
        try {
          // Fetch the authentication type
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
            logoutUrl = config.MICROSOFT_LOGOUT;
          } else if (authType === "Google") {
            logoutUrl = config.GOOGLE_LOGOUT;
          } else {
            throw new Error("Unknown authentication type");
          }

          const response = await fetch(logoutUrl, {
            method: "GET",
            credentials: "include",
          });
          if (response.ok) {
            window.location.href = config.LOGIN_PAGE;
          } else {
            console.error("Logout failed:", response);
          }
        } catch (error) {
          console.error("There was an error logging out", error);
        }
        break;
      case "Generate Token":
        fetch(config.GENERATE_TOKEN, {
          method: "POST",
          credentials: "include",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({}),
        })
          .then((response) => response.json())
          .then((data) => {
            const token = data.token;
            let htmlContent = `
                  <!DOCTYPE html>
                  <html lang="en">
                  <head>
                      <meta charset="UTF-8">
                      <meta name="viewport" content="width=device-width, initial-scale=1.0">
                      <title>Token</title>
                      <style>
                          body {
                              font-family: 'Manrope';
                              margin: 0;
                              padding: 20px;
                              background-color: #f8f9fa;
                          }
                          h1 {
                              margin-top: 0;
                          }
                      </style>
                  </head>
                  <body>
                      <h1>Token</h1>
                      <p>${token}</p>
              `;

            if (token !== "Unable to generate token. Please try again.") {
              htmlContent += `
                      <p>Please copy this token as it won't be visible afterwards.</p>
                  `;
            }

            htmlContent += `
                  </body>
                  </html>
              `;

            openPdfInMinimizedWindow3(htmlContent);
          })
          .catch((error) => {
            console.error("Failed to generate token:", error);
          });
        break;

      case "Prompt":
        setIsPromptMode(true);
        break;

      case "Admin":
        window.location.href = config.ADMIN_PAGE;
        break;

        
      case 'Audit Dashboard':
        window.location.href = config.AUDIT_DASHBOARD_PAGE;
        break;

      case "Browse":
        setIsPromptMode(false);
        break;
      case "Data Completeness":
          window.location.href = config.DATA_COMPLETENESS;
          break;
  

      // case 'Multiple Regulator':
      //   setIsUserProfileDropdownOpen(false);
      //   setShowRegulatorForm(true);
      //   break;

      default:
        break;
    }
  };
  const switchToPrompt = () => {
    setFileUploadVisible(false)
    if (!isPromptMode) {
      setIsPromptMode(true); 
    }
  };
  
  const switchToBrowse = () => {
    if (isPromptMode) {
      setIsPromptMode(false); 
      handleBrowseSubmit(); 
    }
  };
  
  

  const handleDocumentClick = (event) => {
    if (event.target.closest(".user-profile-container") === null) {
      setIsUserProfileDropdownOpen(false);
    }
  };

  document.addEventListener("click", handleDocumentClick);

  const handleComponentUnmount = () => {
    document.removeEventListener("click", handleDocumentClick);
  };

  useEffect(() => {
    return handleComponentUnmount;
  }, []);

  const handleDocumentClick1 = (event) => {
    if (!inputRef.current.contains(event.target)) {
      setSuggestionsVisible(false);
    }
  };

  const [startDate, setStartDate] = useState(null);
  const [endDate, setEndDate] = useState(null);

  const handleStartDateChange = (date) => {
    setStartDate(date);
    if (!endDate) {
      setEndDate(new Date());
    }
  };
  const handleEndDateChange = (date) => {
    setEndDate(date);
  };

  useEffect(() => {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    if (SpeechRecognition) {
      const recognition = new SpeechRecognition();
      recognition.lang = "en-US";
      recognition.interimResults = false;
      recognition.continuous = false;

      recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        setInputText((prevText) => prevText + " " + transcript);
      };

      recognition.onend = () => {
        setIsListening(false);
      };

      recognition.onerror = () => {
        setIsListening(false);
      };

      recognitionRef.current = recognition;
    }
  }, []);

  const handleMicClick = () => {
    if (recognitionRef.current) {
      if (!isListening) {
        recognitionRef.current.start();
        setIsListening(true);
      } else {
        recognitionRef.current.stop();
        setIsListening(false);
      }
    }
  };


  const [userDetails, setUserDetails] = useState(null);
  useEffect(() => {
    const fetchUserDetails = async () => {
      try {
        const response = await axios.get(config.GET_USERNAME_API);
        const data = response.data;
        setUserDetails(data);
      } catch (error) {
        console.error('Error fetching user details:', error);
      }
    };
    fetchUserDetails();
   fetchPublicRegulators();
  }, []);

  const userRoles = userDetails?.role || [];

  const isOnlyRegulatorReader =
  userRoles.length === 1 && userRoles.includes("Regulator Reader");


  const canShowUploadButton = hasRegulatorInList && !isOnlyRegulatorReader;

  const handleInputClick = () => {
    setSuggestionsVisible(true);
  };

  useEffect(() => {
    if (!showRegulatorForm && !isDropdownOpen) {
      scrollToBottom();
    }
  }, [showRegulatorForm, isDropdownOpen]);

  const scrollToBottom = () => {
    if (showRegulatorForm || isDropdownOpen) return;

    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop =
        chatContainerRef.current.scrollHeight;
    }
  };
  const handleLogout = () => {
    window.location.href = "/logout";
  };

  const toggleLogout = () => {
    setIsLogoutVisible(!isLogoutVisible);
  };

  const handleSuggestionClick = (suggestion) => {
    const matchedSonar = sonarsuggestions.find((s) =>
      suggestion.startsWith(s.command)
    );
  
    if (matchedSonar) {
      setInputText(matchedSonar.command);
      setHintText(matchedSonar.hint); // custom state for displaying hint
    } else {
      handleSendMessage(suggestion);
    }
  
    setSuggestionsVisible(false);
    suggestionIndexRef.current = -1;
  };
  

  const [circularCount, setCircularCount] = useState(0);
  const [masterCircularCount, setMasterCircularCount] = useState(0);
  const [masterDirectionCount, setMasterDirectionCount] = useState(0);
  const [latestCircular, setLatestCircular] = useState("");
  const [latestCircularDate, setLatestCircularDate] = useState("");
  const [metadata, setMetadata] = useState({});

  useEffect(() => {
    async function fetchRegulator() {
      try {
        const response = await axios.get(config.GET_REGULATOR_API);
        const data = response.data;
        setRegulator(data.regulator);
        setMetadata(data.metadata);
      } catch (error) {
        console.error("Error fetching regulator:", error);
      }
    }
    fetchRegulator();
  }, []);

  useEffect(() => {
    setChatPlaceholder(placeholderText());
  }, [regulator]);
  
  useEffect(() => {
    if (fileUploadVisible) {
      setQAContext(`/compare documents ${file1Name} ${file2Name}`);
    } else if (regulator) {
      setQAContext(
        regulator === "CUSTOM"
          ? "internal guidelines"
          : `${regulator} all documents`
      );
    }
  }, [fileUploadVisible, file1Name, file2Name, regulator]);
  

  const [showModal, setShowModal] = useState(false);

  const renderCountValue = (key) => {
    return metadata[key] || 0;
  };

  const renderLatestValue = (key) => {
    return metadata[key] || "N/A";
  };

  const formatDate = (dateString) => {
    if (!dateString) {
      return "N/A"; 
    }
    
    const [day, month, year] = dateString.split("-");
    
    if (!day || !month || !year) {
      return "N/A"; 
    }
    
    const formattedDate = new Date(`${year}-${month}-${day}`);
    const options = { day: "numeric", month: "long", year: "numeric" };
    
    return isNaN(formattedDate) ? "N/A" : formattedDate.toLocaleDateString("en-GB", options);
  };
  
 
  
  const renderMetadataRows = (contextLengthLimit = 70) => {
    const rows = [];
    const displayRegulator =
      regulator === "CUSTOM" ? "INTERNAL GUIDELINES" : regulator;
    const qaContextValueTruncated =
      qaContextValue.length > contextLengthLimit
        ? `${qaContextValue.slice(0, contextLengthLimit)}...`
        : qaContextValue;
  
    const firstRow = (
      <div key="top-row" className="metadata-pair">
        <span className="key1">Browse Context: </span>
        <span className="value-Header">{displayRegulator}</span>
        <span className="key1">QA Context: </span>
        <span className="value-Header" title={qaContextValue}>
          {qaContextValueTruncated}
        </span>
      </div>
    );
  
    rows.push(
      <div key="first-row" className="row">
        {firstRow}
        <button className="toggle-link" onClick={() => setShowMore(!showMore)}>
          {showMore ? "less..." : "more..."}
        </button>
      </div>
    );
  
    if (showMore) {
      rows.push(
        <div key="summary-section" className="row-summary">
          <h3 className="metadata-heading">Summary of Documents</h3>
          <div className="summary-section">
  
            <div className="section">
              <h4>Document Counts</h4>
              <div className="table-row">
              <div className="metadata-container">
                  {Object.entries(metadata)
                    .filter(([key]) =>
                      ["Circulars", "Master_Circulars", "Master_Directions", "Acts", "Regulations", "Rules", "Upload_Doc"].includes(key)
                    )
                    .reduce((rows, [key, value], index) => {
                      if (index % 3 === 0) {
                        rows.push([[key, value]]);
                      } else {
                        rows[rows.length - 1].push([key, value]);
                      }
                      return rows;
                    }, [])
                    .map((row, rowIndex) => (
                      <div key={rowIndex} className="metadata-row">
                        {row.map(([key, value], colIndex) => {
                          // 🔹 Create display labels
                          const displayKey = {
                            Master_Circulars: "Master Circulars",
                            Master_Directions: "Master Directions",
                            Upload_Doc: "Upload Doc"
                          }[key] || key;

                          return (
                            <div key={colIndex} className="metadata-item">
                              <strong>{displayKey}:</strong> {value}
                            </div>
                          );
                        })}
                      </div>
                    ))}
                </div>

                  </div>
                </div>
  
            {(metadata["Latest Circular"] || metadata["Latest Circular Date"]) && (
              <div className="section">
                <h4>Latest Circular</h4>
                {metadata["Latest Circular"] && (
                  <div className="metadata-pair">
                    <strong>Latest Circular Name: </strong>
                    <span className="value">{metadata["Latest Circular"]}</span>
                  </div>
                )}
                {metadata["Latest Circular Date"] && (
                  <div className="metadata-pair">
                    <strong>Latest Circular Date: </strong>
                    <span className="value">
                      {formatDate(metadata["Latest Circular Date"])}
                    </span>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      );
    }
  
    return rows;
  };
  
  // Helper to prettify keys (like "Master_Circulars" → "Master Circulars")
  const formatKey = (key) => {
    return key.replace(/_/g, " ");
  };
  
  const [isChatHistoryOpen, setChatHistoryOpen] = useState(false);

  const toggleChatHistory = () => {
    setChatHistoryOpen((prev) => !prev);
  };

  return (
    <div>
      {isErrorModalOpen && (
        <div className="modal" id="errorModal">
          <div className="modal-content">
            <span className="close" onClick={closeModal}>
              &times;
            </span>
            <p id="errorMessage">{errorMessage}</p>
          </div>
        </div>
      )}
      <div
        className={`chat-container ${isPromptMode ? "dark-mode" : "light-mode"} ${
          isSavingChat || ishistoryLoading ? "saving" : ""
        }`}
      >
        {isMobileMenuOpen && (
          <MobileMenu
            chatHistory={chatHistory}
            isOpen={isMobileMenuOpen}
            toggleMenu={toggleMobileMenu}
            handleChatHistoryClick={handleChatHistoryClick}
            activeChatIndex={activeChatIndex}
            handleDeleteChat={handleDeleteChat}
          />
        )}
        <div className="body-container">
          <div className="header-container">
          <div className="complieaze-logo">
        <div className="logo">
          <span style={{ color: "#3F9BA1" }}>Compli</span>
          <span style={{ color: "#000" }}>eaze</span>
        </div>
        <h2 className="complieaze-title">Regulatory compliance assistant</h2>
      </div>

      <div className={`header-content ${showMore ? 'expanded' : 'collapsed'}`}>

                  <div className="header-text">{renderMetadataRows()}</div>

                  {/* Graph Ingestion Progress Message */}
                  {!ingestionInProgress && graphIngestionInProgress && (
                    <span
                      className="graph-ingestion-message"
                      onClick={() => setShowGraphProgressModal(true)}
                      title="Click to view progress details"
                    >
                      {cachedGraphProgress?.status === 'not_started'
                        ? 'Graph Database Ingestion not started yet'
                        : 'Graph Database Ingestion is in progress'}
                    </span>
                  )}

                  {models && (
                    <Tooltip
                    title={
                      <ul style={{ margin: 0, padding: 0, listStyle: "none" }}>
                        <li><strong>Models Used:</strong></li>
                        <li>Changes & References: {models.changes_references}</li>
                        <li>Checklist Creation: {models.checklist_creation}</li>
                        <li>Compare Doc: {models.compare_doc}</li>
                        <li>Question Answering: {models.question_answering}</li>
                      </ul>
                    }
                    arrow
                    placement="top"
                    componentsProps={{
                      tooltip: {
                        sx: {
                          maxWidth: 300,
                          fontSize: "0.95rem",      
                          backgroundColor: "white", 
                          color: "black",           
                          border: "1px solid #ccc", 
                          boxShadow: 2,           
                        },
                      },
                      arrow: {
                        sx: {
                          color: "white", 
                        },
                      },
                    }}
                  >
                      <FontAwesomeIcon icon={faInfoCircle} className="model-info-icon" />
                  </Tooltip>
                  
                  )}
               {!config.SAAS_DEPLOYMENT && (
  <>
                  <button
                    className="regulator-button"
                    variant="outlined"
                    onClick={handleToggleForm}
                  >
                    Select Regulator
                  </button>
                   
                   {showRegulatorForm && (
                    <div className="form-containerrr" ref={formRef}>
                      <IconButton
                        className="close-button"
                        onClick={handleCloseForm}
                      >
                        <CloseIcon />
                      </IconButton>

                            <div className="checkbox-container-regulator">
                            <input
                              type="text"
                              className="regulator-search-bar"
                              placeholder="Search regulators..."
                              value={searchTerm}
                              onChange={(e) => setSearchTerm(e.target.value)}
                            />

                            <label className="checkbox-item">
                            <input
                              type="checkbox"
                              checked={isSelectAll}
                              onChange={handleSelectAllChange}
                            />
                            Select All
                          </label>
                              <div className="checkbox-items-grid">
                              {regulators
                                  .filter((regulator) =>
                                    regulator.toLowerCase().includes(searchTerm.toLowerCase())
                                  )
                                  .map((regulator, index) => (
                                    <label
                                      key={index}
                                      className="checkbox-item"
                                      title={regulator}
                                    >
                                      <input
                                        type="checkbox"
                                        value={regulator}
                                        onChange={() => handleRegulatorChange(regulator)}
                                        checked={selectedRegulator.includes(regulator)}
                                      />
                                      {regulator.length > 25 ? `${regulator.slice(0, 25)}...` : regulator}
                                    </label>
                                ))}

                        </div>
                    </div>

                      <button
                        className="regulator-submit-button"
                        variant="contained"
                        color="primary"
                        onClick={handleSubmit}
                      >
                        Submit
                      </button>
                      
                      {isFormLoading && (
                        <div className="form-loader-container">
                          <div className="formloader"></div>
                        </div>
                      )}
                    </div>
                  )}
                  </>
               )}

                {config.SAAS_DEPLOYMENT && tokenUsage !== null && (
                  <Tooltip 
                    title={`Plan: ${subscriptionPlan} | Full Usage: ${tokenUsage}`} 
                    arrow 
                    placement="top"
                  >
                    <div className="token-usage-header">
                      <div>
                        Plan: <strong>{subscriptionPlan}</strong>
                      </div>
                      <div>
                        Usage: <strong>{String(tokenUsage)}</strong>
                      </div>
                    </div>
                  </Tooltip>
                )}

                  <div className="user-profile-container">
                {userDetails ? (
                  <>
                    {/* <span className="user-name">
                      {userDetails.firstname}{" "}{userDetails.lastname}
                    </span> */}
                    <button
                      id="profile-btn"
                      className="user-profile-button"
                      type="button"
                      onClick={toggleUserProfileDropdown}
                    >
                      <div className="user-profile-initials">
                        {userDetails.firstname[0].toUpperCase()}
                        {userDetails.lastname[0].toUpperCase()}
                      </div>
                      <div className="user-tooltip">
                              {userDetails.firstname} {userDetails.lastname}
                            </div>
                    </button>
                  </>
                ) : (
                  <button
                    id="profile-btn"
                    className="user-profile-button"
                    type="button"
                    onClick={toggleUserProfileDropdown}
                  >
                    <div className="user-profile-initials">--</div>
                  </button>
                )}
                
                {isUserProfileDropdownOpen && (
                  <div className="user-profile-dropdown">
                    <div onClick={() => handleUserOptionClick("Logout")}>
                    <FiLogOut className="dropdown-icon" />
                      Logout
                    </div>
                    {(isSuperAdmin || isBillingAdmin) && (
                      <div onClick={() => handleUserOptionClick("Admin")}>
                        <FaUserShield className="dropdown-icon" />
                        Admin
                      </div>
                    )}
                    {(isSuperAdmin || isAuditAdmin) && (
                      <div onClick={() => handleUserOptionClick("Audit Dashboard")}>
                         <BsClipboardData className="dropdown-icon" />
                        Audit Dashboard
                      </div>
                    )}
                    {/* {isSuperAdmin && (
                      <div onClick={() => setShowIngestionPopup(true)}>Data Ingestion</div>
                    )} */}
                  </div>
                )}
              </div>

                </div>


          </div>
       <div className="chat-main-container">
    <div className={`sidebar-container ${isCollapsed ? "collapsed" : ""}`}>
      <div className={`chat-sidebar ${isPromptMode ? "dark-mode" : "light-mode"}`}>

        <button className="collapse-toggle" onClick={() => setIsCollapsed(!isCollapsed)}>
          {isCollapsed ? <FaAngleRight /> : <FaAngleLeft />}
        </button>

        {isPromptMode && (
          <button
            id="newchat"
            className="new-chat-button"
            onClick={handleNewChat}
          >
            {isCollapsed ? <FaPlus /> : "New Chat"}
          </button>
        )}

        <button className="browse-mode-button" onClick={switchToPrompt}>
          {isCollapsed ? <FaRobot /> : "Prompt"}
        </button>

        <button className="browse-mode-button" onClick={switchToBrowse}>
          {isCollapsed ? <BiSearchAlt /> : "Browse"}
        </button>

        {hasRegulatorInList && (
          <div className="browse-mode-button" onClick={handleIconClick}>
            <input
              type="file"
              id="file-input"
              style={{ display: "none" }}
              multiple
            />
            <label className="upload-btn-icon">
              {isCollapsed ? (
                <FaUpload title="Upload File" className="upload-icon" />
              ) : (
                <>
                Upload
                </>
              )}
            </label>
          </div>
        )}
      
      {isPromptMode && !isCollapsed && (
          <div className="chat-history-dropdown">
            <button className="dropdown-toggle" onClick={toggleChatHistory}>
              {isChatHistoryOpen ? "▼ Chat History" : "► Chat History"}
            </button>

            {isChatHistoryOpen && (
              <div className="chat-history">
                <input
                  type="text"
                  className="chat-history-search-bar"
                  placeholder="Search chat name..."
                  value={chatSearchTerm}
                  onChange={(e) => setChatSearchTerm(e.target.value)}
                />
                {chatHistory
                  .filter(chat =>
                    chat.name.toLowerCase().includes(chatSearchTerm.toLowerCase())
                  )
                  .map((chat, index) => (
                    <div
                      key={index}
                      className={`chat-history-entry ${
                        index === activeChatIndex ? "active" : ""
                      }`}
                      onClick={() => handleChatHistoryClick(index)}
                    >
                      {chat.name}
                      <button
                      className="delete-button"
                      onClick={(event) => handleDeleteChat(index, event)}
                    >
                      <FontAwesomeIcon icon={faTrash} />
                    </button>
                    </div>
                ))}
              </div>
            )}
          </div>
        )}

      </div>

      <div className="dataeaze-logo">
        {!isCollapsed && (
          <>
            product by{" "}
            <img
              src="/dataease-logo.png"
              className="footer-image-dataeaze"
              alt="User"
            />
          </>
        )}
      </div>
    </div>
          <Modal
            isOpen={modalOpen}
            onClose={() => setModalOpen(false)}
            data={modalData}
          />
          <div
            className={`chat-content ${
              isSavingChat || ishistoryLoading ? "saving" : ""
            } ${showMore ? "expanded" : "collapsed"}`}
          >

            
            {isPromptMode ? (
              <>
                <div className="chat-details">
                  <div
                    className={`chat-placeholder ${
                      chatPlaceholder ? "visible" : ""
                    }`}
                  >
                    {chatPlaceholder} 
                  </div>
                  <div className="chat-messages" ref={chatContainerRef}>
                    {(ingestionInProgress || graphIngestionInProgress) && (
                      ingestionInProgress ? (
                        <div style={{
                          position: 'absolute',
                          top: '50%',
                          left: '50%',
                          transform: 'translate(-50%, -50%)',
                          width: '90%',
                          maxWidth: '600px',
                          zIndex: 10
                        }}>
                          <IngestionProgress />
                        </div>
                      ) : (
                        <IngestionProgress />
                      )
                    )}

                    {messages.map((message, index) => (
                      <div
                        key={index}
                        className={`message ${
                          message.isUser ? "user-message" : "bot-message"
                        }`}
                      >
                        <div
                          className={`message-content ${
                            message.isUser ? "user-content" : "bot-content"
                          }`}
                        >
                          {message.isUser ? (
                            <div className="user-icon">
                              {/* <img src="/account_circle.png" alt="User" /> */}
                              <FaRegUser />
                            </div>
                          ) : (
                            <div className="bot-icon">
                              <img src="bot-removebg-preview.png" alt="User" />
                            </div>
                          )}
                          <div
                            className={`message-text ${
                              message.isUser ? "user-text" : "bot-text"
                            }`}
                          >
                            {message.isUser ? (
                              message.text
                            ) : (
                              <>
                                <div className="bot-response">
                                  {message.text}
                                </div>
                              </>
                            )}
                          </div>
                        </div>
                        {fileUploadVisible &&
                            (
                              (message.isUser && typeof message.text === "string" && message.text.startsWith("/comparedoc")) ||
                              message.command === "/comparedoc"
                            ) && (
                        <>
                          <div className="file-upload">
                            <div className="file-upload-container">
                        <h3>Select File 1</h3>
                        <div className="file-box"
                       onDragOver={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                      }}
                        onDrop={(e) => handleDrop(e, 0)}>
                        <input
                          type="file"
                          id="file1"
                          className="file-input"
                          accept=".pdf,.doc,.docx" 
                          onChange={(e) => {
                            const file = e.target.files[0];
                            if (file) {
                              const allowedTypes = ["application/pdf", "application/msword", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"];
                              if (allowedTypes.includes(file.type)) {
                                handleFileUpload(e, 0);
                                setFile1Name(file.name); 
                              } else {
                                alert("Only PDF and Word documents (.doc, .docx) are allowed!");
                                e.target.value = ""; 
                              }
                            }
                          }}
                          style={{ display: "none" }} 
                        />
                          <label htmlFor="file1" className="file-label">
                            <span>Choose a file or drag and drop it here</span>
                            <button
                              type="button"
                              className="upload-btn"
                              onClick={() => document.getElementById("file1").click()}
                            >
                              Select File
                            </button>
                          </label>
                        </div>
                        {file1Name && <p className="file-name">Selected File: {file1Name}</p>}
                      </div>

                      <div className="file-upload-container">
                        <h3>Select File 2</h3>
                        <div className="file-box"
                        onDragOver={(e) => {
                          e.preventDefault();
                          e.stopPropagation();
                        }}
                         onDrop={(e) => handleDrop(e, 1)}>
                        <input
                            type="file"
                            id="file2"
                            className="file-input"
                            accept=".pdf,.doc,.docx" 
                            onChange={(e) => {
                              const file = e.target.files[0];
                              if (file) {
                                const allowedTypes = [
                                  "application/pdf",
                                  "application/msword",
                                  "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                                ];
                                if (allowedTypes.includes(file.type)) {
                                  handleFileUpload(e, 1);
                                  setFile2Name(file.name); 
                                } else {
                                  alert("Only PDF and Word documents (.doc, .docx) are allowed!");
                                  e.target.value = ""; 
                                }
                              }
                            }}
                            style={{ display: "none" }} 
                          />

                          <label htmlFor="file2" className="file-label">
                            <span>Choose a file or drag and drop it here</span>
                            <button
                              type="button"
                              className="upload-btn"
                              onClick={() => document.getElementById("file2").click()}
                            >
                              Select File
                            </button>
                          </label>
                        </div>
                        {file2Name && <p className="file-name">Selected File: {file2Name}</p>}
                      </div>
                    </div>
                    <div className="compare_button">
                    <button
                      type="button"
                      className="compare-button"
                      onClick={() => handleCompareDocuments1(file1, file2)}
                    >
                      Compare Documents
                    </button>
                    <button
                      type="button"
                      className="compare-button"
                      onClick={fetchComparedDocResults}
                    >
                      Show Result
                    </button>
                    </div>
                    {CompareErrorMessage && <p className="error-message">{CompareErrorMessage}</p>}
                  </>
                )}



                        {message.isUser ? null : (
                          <hr
                            className={`message-divider ${
                              message.isUser ? "user-divider" : "bot-divider"
                            }`}
                          />
                        )}
                        {ContentType !== 'DzAuditorUiComponent' && (
                          <div>
                        {!message.isUser && (
                          <div className="message-actions">
                            <button
                              className={`icon-button ${thumbsUpClicked ? 'thumbs-up-active' : ''}`}
                              onClick={() => handleFeedback(index, "like")}
                            >
                              <ThumbsUp
                                className="w-4 h-4 text-gray-500 thumbs-up-icon"
                                fill={message.liked ? "#2EBDD1" : "none"}
                                stroke={message.liked ? "#2EBDD1" : "#000"}
                              />
                            </button>
                            <button
                              className={`icon-button ml-2 ${thumbsDownClicked ? 'thumbs-down-active' : ''}`}
                              onClick={() => handleFeedback(index, "dislike")}
                            >
                              <ThumbsDown
                                className="w-4 h-4 text-gray-500 thumbs-down-icon"
                                fill={message.disliked ? "#2EBDD1" : "none"}
                                stroke={message.disliked ? "#2EBDD1" : "#000"}
                              />
                            </button>
                          </div>
                        )}
                        </div>
                      )}

                      {openImage && (
                        <div className="image-modal-overlay">
                          <div className="image-modal-content">
                            <button className="image-modal-close" onClick={() => setOpenImage(false)}>X</button>

                            {isHighlightLoading ? (
                              <p>Loading highlight...</p>
                            ) : highlightData?.message === "No data found" ? (
                              <p>No data found for the given span.</p>
                            ) : highlightData?.image ? (
                              <div className="image-container" style={{ position: "relative", display: "flex" }}>
                                <img
                                  src={`data:image/png;base64,${highlightData.image}`}
                                  alt="Highlighted"
                                  style={{ maxWidth: "50%", height: "auto" }}
                                />
                                {highlightData.bbox && (
                                  <div
                                    className="image-highlight-box"
                                    style={{
                                      position: "absolute",
                                      border: "2px solid red",
                                      // left: `${highlightData.bbox[0] / 2}px`,
                                      top: `${highlightData.bbox[1] / 2}px`,
                                      width: `${(highlightData.bbox[2] - highlightData.bbox[0]) / 2}px`,
                                      height: `${(highlightData.bbox[3] - highlightData.bbox[1]) / 2}px`,
                                      pointerEvents: "none"
                                    }}
                                  />
                                )}
                              </div>
                            ) : (
                              <p>Image not available</p>
                            )}
                          </div>
                        </div>
                      )}

                        {feedbackFormVisible && (
                          <div className="modal-overlay-feedback">
                            <div className="modal-content-feedback">
                              <h2>Feedback</h2>
                              <p>Please provide details:</p>
                              <textarea
                                placeholder="What was satisfying about this response?"
                                value={feedbackText}
                                onChange={(e) => setFeedbackText(e.target.value)}
                              />
                              <p className="feedback-note">
                                Submitting this report will send the current conversation to
                                Dataeaze organization and store it with your feedback for future
                                improvements to our application. Your input is valuable in helping
                                us enhance our services and user experience. We appreciate your
                                time and effort in providing this feedback, as it directly
                                contributes to the ongoing development and refinement of our
                                AI-assisted tools.
                              </p>
                              <div className="modal-buttons-feedback">
                                <button onClick={handleCloseModal}>Cancel</button>
                                <button onClick={() => handleLikeSubmit(selectedFeedback.type === "like")}>Submit</button>

                              </div>
                            </div>
                          </div>
                        )}
                        {dislikeFormVisible && (
                          <div className="modal-overlay-feedback">
                            <div className="modal-content-feedback">
                              <h2>Feedback</h2>
                              <label className="label-feed" htmlFor="dislike-option">
                                What type of issue do you wish to report? <span className="required">*</span>
                              </label>
                              <select
                                id="dislike-option"
                                value={dislikeOption}
                                onChange={(e) => setDislikeOption(e.target.value)}
                                className="dislike-dropdown-feedback"
                              >
                                <option value="">Select an option</option>
                                <option value="UI Bug">UI Bug</option>
                                <option value="Harmful Content">Harmful Content</option>
                                <option value="Did not fully follow my request">Did not fully follow my request</option>
                                <option value="Incorrect Response">Incorrect Response</option>
                                <option value="Other">Other</option>
                              </select>

                              <label className="label-feed" htmlFor="dislike-details">
                                Please provide details:
                              </label>
                              <textarea
                                id="dislike-details"
                                placeholder="What was unsatisfying about this response?"
                                value={dislikeDetails}
                                onChange={(e) => setDislikeDetails(e.target.value)}
                              />
                              {dislikeOption === "Incorrect Response" && (
                                <div>
                                  <label className="label-feed" htmlFor="correct-response">
                                    Correct Response:
                                  </label>
                                  <textarea
                                    id="correct-response"
                                    placeholder="What should the correct response be?"
                                    value={correctResponse}
                                    onChange={(e) => setCorrectResponse(e.target.value)}
                                  />
                                </div>
                              )}

                              <div className="star-rating">
                                <label className="label-feed">Rate your experience:</label>
                                {[1, 2, 3, 4, 5].map((star) => (
                                  <Star
                                    key={star}
                                    size={24}
                                    onClick={() => handleRatingChange(star)}
                                    fill={star <= rating ? "#FFD700" : "none"}
                                    stroke={star <= rating ? "#FFD700" : "#000"}
                                    style={{ cursor: "pointer" }}
                                  />
                                ))}
                              </div>

                              <p className="feedback-note">
                                Submitting this report will send the current conversation to
                                Dataeaze organization and store it with your feedback for future
                                improvements.
                              </p>
                              <div className="modal-buttons-feedback">
                                <button onClick={handleCloseModal}>Cancel</button>
                                <button onClick={() => handleDislikeSubmit(selectedFeedback.type === "dislike")}>
                                  Submit
                                </button>
                              </div>
                            </div>
                          </div>
                        )}


                      </div>
                    ))}
                    <div ref={scrollToBottom}></div>
                  </div>
                  {isLoading && (
                    <div className="loader-container">
                      <div className="loader">
                      <div className="loader-circle"></div>
                      <span className="loading-text">Loading...</span>
                      </div>
                      <button 
                        className="cancel-button" 
                        onClick={handleCancelSearch}
                      >
                        Cancel
                      </button>
                    </div>
                  )}
                   {ishistoryLoading && (
                    <div className="loader-containerr">
                    <div className="loaderr"></div>
                  </div>
                  )}
                   <div
                        className={`suggestions-container ${
                          suggestionsVisible ? "visible" : ""
                        }`}
                      >
                        {suggestionsVisible && (
                          <ul className="suggestions-list">
                            {suggestions.map((suggestion, index) => (
                              <li
                                key={index}
                                className={`suggestion-item ${
                                  index === selectedSuggestionIndex
                                    ? "selected-suggestion"
                                    : ""
                                }`}
                                onClick={() =>
                                  handleSuggestionClick(suggestion)
                                }
                              >
                                {suggestion}
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>

                  <div className="input-box-container">
                      <FontAwesomeIcon
                        icon={faMicrophone}
                        className={`mic-icon ${isListening ? "listening" : ""}`}
                        onClick={ingestionInProgress ? null : handleMicClick}
                        title={ingestionInProgress ? "Data ingestion in progress" : "Speak"}
                        style={{
                          marginRight: "10px",
                          cursor: ingestionInProgress ? "not-allowed" : "pointer",
                          color: isListening ? "red" : "#333",
                          opacity: ingestionInProgress ? 0.5 : 1
                        }}
                      />
                    <div className="input-content">
                    <div className="input-wrapper">
                    {/* <div className="spelling-suggestions">
                        {spellingSuggestions.map((s, i) => (
                          <button
                            key={i}
                            className="suggestion-chip"
                            onClick={() => handleSpellSuggestionClick(s)}
                          >
                            {s}
                          </button>
                        ))}
                      </div>   */}
                     <input
                        ref={inputRef}
                        type="text"
                        value={inputText}
                        onChange={handleInputChange}
                        onKeyDown={handleInputKeyDown}
                        placeholder={ingestionInProgress ? "Data ingestion in progress..." : "Enter your query"}
                        className="input-box"
                        disabled={isLoading || ingestionInProgress}
                        spellCheck={true} 
                      />  
                      {config.SAAS_DEPLOYMENT && (
                        <div className="advanced-icons">  

                          {/* Directly show advanced controls without toggle */}
                          <div className="advanced-controls-icons">
                            <Tooltip title="Search before date" placement="top">
                              <FontAwesomeIcon
                                icon={faCalendarAlt}
                                className="sonar-icon"
                                onClick={() => {
                                  setShowStartDate(true);
                                  setShowEndDate(false);
                                  setShowContextDropdown(false);
                                }}
                              />
                            </Tooltip>

                            <Tooltip title="Search after date" placement="top">
                              <FontAwesomeIcon
                                icon={faCalendarAlt}
                                className="sonar-icon"
                                onClick={() => {
                                  setShowStartDate(false);
                                  setShowEndDate(true);
                                  setShowContextDropdown(false);
                                }}
                              />
                            </Tooltip>

                            <Tooltip title="Context-based search" placement="top">
                              <FontAwesomeIcon
                                icon={faChevronDown}
                                className="sonar-icon"
                                onClick={() => {
                                  setShowStartDate(false);
                                  setShowEndDate(false);
                                  setShowContextDropdown(true);
                                }}
                              />
                            </Tooltip>

                            {/* Domain Dropdown */}
                            <div
                              className="domain-dropdown-wrapper"
                              ref={domainDropdownRef} 
                            >
                              <div
                                className="domain-dropdown-toggle"
                                onClick={() => setShowDomainDropdown((prev) => !prev)}
                                title={
                                  selectedDomains.length > 0
                                    ? selectedDomains.join(", ")
                                    : "Select Domain"
                                }
                              >
                                <span className="selected-domains-text">
                                  {(() => {
                                    const text = selectedDomains.join(", ");
                                    return text.length > 40 ? text.slice(0, 40) + "..." : text || "Select Domain";
                                  })()}
                                </span>
                                <span className="dropdown-arrow">▼</span>
                              </div>

                              {showDomainDropdown && (
                                <div className="domain-dropdown-menu">
                                  <input
                                    type="text"
                                    className="domain-search"
                                    placeholder="Search domain..."
                                    value={domainSearch}
                                    onChange={(e) => setDomainSearch(e.target.value)}
                                  />
                                  <div className="domain-options">
                                    {domains
                                      .filter((d) =>
                                        d.toLowerCase().includes(domainSearch.toLowerCase())
                                      )
                                      .map((domain, idx) => {
                                        const isSelected = selectedDomains.includes(domain);
                                        return (
                                          <label key={idx} className="domain-option">
                                            <input
                                              type="checkbox"
                                              checked={isSelected}
                                              onChange={() => {
                                                setSelectedDomains((prev) =>
                                                  prev.includes(domain)
                                                    ? prev.filter((item) => item !== domain)
                                                    : [...prev, domain]
                                                );
                                              }}
                                            />
                                            {domain}
                                          </label>
                                        );
                                      })}

                                    {/* Other option */}
                                    <label className="domain-option">
                                      <input
                                        type="checkbox"
                                        checked={selectedDomains.includes("Other")}
                                        onChange={() => {
                                          setSelectedDomains((prev) =>
                                            prev.includes("Other")
                                              ? prev.filter((item) => item !== "Other")
                                              : [...prev, "Other"]
                                          );
                                        }}
                                      />
                                      Other
                                    </label>

                                    {selectedDomains.includes("Other") && (
                                      <input
                                        type="text"
                                        className="other-domain-input"
                                        placeholder="Enter custom domain"
                                        value={customDomain}
                                        onChange={(e) => setCustomDomain(e.target.value)}
                                      />
                                    )}
                                  </div>
                                </div>
                              )}
                            </div>
                          </div>

                          {/* Conditional Calendar/Dropdown Inputs */}
                          {showStartDate && (
                            <input
                              type="date"
                              value={sonarStartDate}
                              onChange={(e) => {
                                setSonarStartDate(e.target.value);
                                setInputText(`search_before_date_filter: ${e.target.value}`);
                                setShowStartDate(false);
                              }}
                            />
                          )}

                          {showEndDate && (
                            <input
                              type="date"
                              value={sonarEndDate}
                              onChange={(e) => {
                                setSonarEndDate(e.target.value);
                                setInputText(`search_after_date_filter: ${e.target.value}`);
                                setShowEndDate(false);
                              }}
                            />
                          )}

                          {showContextDropdown && (
                            <select
                              className="context-dropdown"
                              value={contextSize}
                              onChange={(e) => {
                                setContextSize(e.target.value);
                                setInputText(`search_context_size: ${e.target.value}`);
                                setShowContextDropdown(false);
                              }}
                            >
                              <option value="high">High</option>
                              <option value="medium">Medium</option>
                              <option value="low">Low</option>
                            </select>
                          )}
                        </div>
                      )}

                    </div>          
                      <PopupForm
                        isOpen={isPopupOpen}
                        onClose={handleClosePopup}
                        onSubmit={handleFormSubmit}
                      />
                     
                      <button
                        id="autoclick"
                        onClick={() => handleSendMessage()}
                        className="send-button"
                        disabled={isLoading || ingestionInProgress}
                        style={{
                          opacity: (isLoading || ingestionInProgress) ? 0.5 : 1,
                          cursor: (isLoading || ingestionInProgress) ? 'not-allowed' : 'pointer'
                        }}
                      >
                        <div className="send-button-image">
                          <img
                            src={process.env.PUBLIC_URL + "/white_arrow.png"}
                            alt="User Profile"
                          />
                        </div>
                      </button>
                    </div>
                   
                    <button
                      className="clear-chat-button"
                      onClick={() => {
                        setResponseData([]);
                        setMessages([]);
                        setChatPlaceholder(placeholderText());
                        setQAContext(`${regulator} all documents`);
                        fetchRegulator();
                      }}
                    >
                      Clear Chat
                    </button>
                  </div>
               
                </div>
              </>
            ) : (
              <>
               
                {/* <hr className="browse-divider" /> */}
                <div className="browse-mode-content">
                  {hasRegulatorInList && (
                    <div className="checklist-tabs-header">
                      <div className="checklist-tabs-container">
                        <button
                          className={searchMode === "DOCUMENT" ? "checklist-tab active" : "checklist-tab"}
                          onClick={() => {
                            setSearchMode("DOCUMENT");
                        
                            setSelectedRows([]);
                            setSelectedRowsData([]);
                            setShowActionDropdown(false);
                            setIsRCMTitlePopupOpen(false);
                            setRcmTitle("");
                        
                            debouncedBrowseSubmit("DOCUMENT");
                          }}
                        >
                          Checklist
                        </button>
                        <button
                          className={searchMode === "RCM" ? "checklist-tab active" : "checklist-tab"}
                          onClick={() => {
                            setSearchMode("RCM");
                        
                            setSelectedRows([]);
                            setSelectedRowsData([]);
                            setShowActionDropdown(false);
                            setIsRCMTitlePopupOpen(false);
                            setRcmTitle("");
                        
                            debouncedBrowseSubmit("RCM");
                          }}
                        >
                          RCM
                        </button>

                        <button
                          className={searchMode === "RCM_for_Transcript" ? "checklist-tab active" : "checklist-tab"}
                          onClick={() => {
                            setSearchMode("RCM_for_Transcript");
                        
                            setSelectedRows([]);
                            setSelectedRowsData([]);
                            setShowActionDropdown(false);
                            setIsRCMTitlePopupOpen(false);
                            setRcmTitle("");
                        
                            debouncedBrowseSubmit("RCM_for_Transcript");
                          }}
                        >
                          RCM for Transcript
                        </button>
                      </div>
                      {canShowUploadButton && (
                        <button
                          className="upload-button"
                          onClick={handleIconClick}
                        >
                          <span>Upload</span>
                          <svg width="16" height="16" viewBox="0 0 16 16">
                            <path
                              d="M8 2V10M8 2L5 5M8 2L11 5M3 10V13H13V10"
                              stroke="currentColor"
                              strokeWidth="2"
                              strokeLinecap="round"
                              strokeLinejoin="round"
                            />
                          </svg>
                        </button>
                      )}

                    </div>
                  )}

                  <div className="search-container-wrapper">
                    <div className="search-form-container">
                      <div className="search-form-row search-main-row">
                        <div className="form-field-with-label">
                          <label className="form-field-label">Search Type</label>
                          <div className="dropdown-wrapper-new">
                            <select
                              className="browsee-dropdown-new"
                              onChange={handleSecondDropdownChange}
                              value={selectedOption}
                            >
                              <option value="Context">Content Based Search</option>
                              <option value="Title">Title of Circular</option>
                              <option value="Circular Number">Circular Number</option>
                            </select>
                          </div>
                        </div>
                        <div className="form-field-with-label">
                          {/* <label className="form-field-label">Enter the search input</label> */}
                          <div className="input-wrapper-with-cancel">
                            <input
                              type="text"
                              placeholder="Enter your input"
                              className="inputt-box-new"
                              value={browseInputText}
                              onChange={handleBrowseInputChange}
                            />
                            {browseInputText && (
                              <button
                                type="button"
                                onClick={() => setBrowseInputText("")}
                                className="input-clear-button"
                                aria-label="Clear input"
                              >
                                <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                                  <path d="M12 4L4 12M4 4L12 12" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                                </svg>
                              </button>
                            )}
                          </div>
                        </div>
                        <div className="date-range-field-with-label">
                          <label className="form-field-label date-range-label">
                            {searchMode === "RCM" 
                              ? "SOP upload date" 
                              : "Circular Release Date Timeframe"}
                          </label>
                          <div className="date-pickers-container">
                            <div className="date-picker-wrapper-new">
                              <DatePicker
                                selected={startDate}
                                onChange={handleStartDateChange}
                                selectsStart
                                startDate={startDate}
                                endDate={endDate}
                                dateFormat="dd/MM/yyyy"
                                placeholderText="Start Date"
                                className="date-picker-new"
                              />
                              {startDate ? (
                                <button
                                  type="button"
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    setStartDate(null);
                                  }}
                                  className="date-clear-button"
                                  aria-label="Clear start date"
                                >
                                  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                                    <path d="M12 4L4 12M4 4L12 12" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                                  </svg>
                                </button>
                              ) : (
                                <img
                                  src="/calendar-icon.png"
                                  alt="Calendar Icon"
                                  className="calendar-icon-new"
                                />
                              )}
                            </div>
                            <div className="date-picker-wrapper-new">
                              <DatePicker
                                selected={endDate}
                                onChange={handleEndDateChange}
                                selectsEnd
                                startDate={startDate}
                                endDate={endDate}
                                minDate={startDate}
                                dateFormat="dd/MM/yyyy"
                                placeholderText="End Date"
                                className="date-picker-new"
                              />
                              {endDate ? (
                                <button
                                  type="button"
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    setEndDate(null);
                                  }}
                                  className="date-clear-button"
                                  aria-label="Clear end date"
                                >
                                  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                                    <path d="M12 4L4 12M4 4L12 12" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                                  </svg>
                                </button>
                              ) : (
                                <img
                                  src="/calendar-icon.png"
                                  alt="Calendar Icon"
                                  className="calendar-icon-new"
                                />
                              )}
                            </div>
                          </div>
                        </div>
                        <div className="form-field-with-label submit-button-wrapper">
                          <label className="form-field-label" style={{ visibility: 'hidden' }}>Submit</label>
                          <button
                            onClick={() => handleBrowseSubmit(searchMode)}
                            className="submitt-button-new"
                          >
                            Submit
                          </button>
                        </div>
                      </div>
                    </div>

                    {hasRegulatorInList && (
                      <>

                        {isRCMTitlePopupOpen && (
                          <div
                            style={{
                              position: "fixed",
                              top: 0,
                              left: 0,
                              right: 0,
                              bottom: 0,
                              backgroundColor: "rgba(0, 0, 0, 0.5)",
                              display: "flex",
                              justifyContent: "center",
                              alignItems: "center",
                              zIndex: 2000,
                            }}
                            onClick={() => {
                              setIsRCMTitlePopupOpen(false);
                              setRcmTitle("");
                            }}
                          >
                            <div
                              style={{
                                backgroundColor: "white",
                                padding: "24px",
                                borderRadius: "8px",
                                boxShadow: "0 4px 16px rgba(0,0,0,0.2)",
                                minWidth: "500px",
                                maxWidth: "600px",
                              }}
                              onClick={(e) => e.stopPropagation()}  
                            >
                              <h3 style={{ marginTop: 0, marginBottom: "24px", fontSize: "20px", fontWeight: 600 }}>
                                RCM Details
                              </h3>
                              
                              {/* RCM Title Input */}
                              <div style={{ marginBottom: "24px" }}>
                                <label style={{ 
                                  fontSize: "14px", 
                                  fontWeight: 500, 
                                  marginBottom: "8px",
                                  display: "block",
                                  color: "#333"
                                }}>
                                  Title:
                                </label>
                                <input
                                  type="text"
                                  value={rcmTitle}
                                  onChange={(e) => setRcmTitle(e.target.value)}
                                  style={{
                                    width: "100%",
                                    padding: "10px 12px",
                                    fontSize: "14px",
                                    border: "1px solid #ccc",
                                    borderRadius: "4px",
                                    boxSizing: "border-box",
                                  }}
                                  autoFocus
                                  onKeyPress={(e) => {
                                    if (e.key === "Enter" && rcmTitle.trim()) {
                                      handleBulkRCMGenerateWithTitle();
                                    }
                                  }}
                                />
                              </div>

                              {/* Selected Documents List */}
                              {selectedRowsData.length > 0 && (
                                <div style={{ marginBottom: "24px" }}>
                                  {(() => {
                                    // Calculate total document count
                                    let totalCount = 0;
                                    selectedRowsData.forEach((row) => {
                                      const rowData = currentData.find(r => r.id === row.id);
                                      if (rowData?.documents && rowData.documents.length > 0) {
                                        totalCount += rowData.documents.length;
                                      } else if (rowData?.subject) {
                                        totalCount += 1;
                                      } else {
                                        totalCount += 1;
                                      }
                                    });
                                    return (
                                      <label style={{ 
                                        fontSize: "14px", 
                                        fontWeight: 500, 
                                        marginBottom: "8px",
                                        display: "block",
                                        color: "#333"
                                      }}>
                                        Selected Documents ({totalCount}):
                                      </label>
                                    );
                                  })()}
                                  <div style={{
                                    maxHeight: "200px",
                                    overflowY: "auto",
                                    border: "1px solid #e0e0e0",
                                    borderRadius: "4px",
                                    padding: "12px"
                                  }}>
                                    <ol style={{
                                      margin: 0,
                                      paddingLeft: "0px",
                                      fontSize: "14px",
                                      color: "#555"
                                    }}>
                                      {(() => {
                                        let globalCounter = 0;
                                        return selectedRowsData.flatMap((row, rowIndex) => {
                                          const rowData = currentData.find(r => r.id === row.id);
                                          if (!rowData) return [];
                                          
                                          // Get all SOP Titles from documents array or subject
                                          let sopTitles = [];
                                          if (rowData.documents && rowData.documents.length > 0) {
                                            // Get all documents' subjects as SOP Titles
                                            sopTitles = rowData.documents.map((doc) => {
                                              return doc.subject || "N/A";
                                            });
                                          } else if (rowData.subject) {
                                            sopTitles = [rowData.subject];
                                          } else {
                                            sopTitles = ["N/A"];
                                          }
                                          
                                          // Return all SOP titles for this row with continuous numbering
                                          return sopTitles.map((sopTitle, docIndex) => {
                                            globalCounter++;
                                            return (
                                              <li key={`${rowIndex}-${docIndex}`} style={{ marginBottom: "4px" }}>
                                                {globalCounter}. {sopTitle}
                                              </li>
                                            );
                                          });
                                        });
                                      })()}
                                    </ol>
                                  </div>
                                </div>
                              )}
                              
                              <div style={{ display: "flex", gap: "10px", justifyContent: "flex-start" }}>
                                <button
                                  onClick={handleBulkRCMGenerateWithTitle}
                                  disabled={!rcmTitle.trim()}
                                  style={{
                                    padding: "8px 16px",
                                    backgroundColor: rcmTitle.trim() ? "#007bff" : "#ccc",
                                    color: "white",
                                    border: "none",
                                    borderRadius: "4px",
                                    cursor: rcmTitle.trim() ? "pointer" : "not-allowed",
                                    fontSize: "14px",
                                  }}
                                >
                                  Submit
                                </button>
                                
                                <button
                                  onClick={() => {
                                    setIsRCMTitlePopupOpen(false);
                                    setRcmTitle("");
                                  }}
                                  style={{
                                    padding: "8px 16px",
                                    backgroundColor: "#f0f0f0",
                                    border: "1px solid #ccc",
                                    borderRadius: "4px",
                                    cursor: "pointer",
                                    fontSize: "14px",
                                  }}
                                >
                                  Cancel
                                </button>
                              </div>
                            </div>
                          </div>
                        )}
                      </>
                    )}
                  </div>


                  <input
                    type="file"
                    id="file-input"
                    style={{ display: "none" }}
                    multiple
                  />

                  <PopupForm
                    isOpen={isPopupOpen}
                    onClose={handleClosePopup}
                    onSubmit={handleFormSubmit}
                  />

                  {isBrowseLoading && (
                    <div className="browse-loader-container">
                      <div className="loader">
                        <div className="loader-circle"></div>
                        <span className="loading-text">Loading...</span>
                      </div>
                      <button 
                        className="cancel-button" 
                        onClick={handleCancelSearch}
                      >
                        Cancel
                      </button>
                    </div>
                  )}


                  {!isBrowseLoading && noDataMessage && (
                    <div className="no-data-message">{noDataMessage}</div>
                  )}
                  {viewMode === "list" && apiResponse.length > 0 && (
                    <div className="table-container1">
                      {hasRegulatorInList && searchMode === "DOCUMENT" && (
                        <div className="generate-checklist-container">
                          <div className="title-and-generate-wrapper">
                            <div className="table-title-text">
                              Checklist Generation History
                            </div>
                          </div>
                        </div>
                      )}
                      {hasRegulatorInList && searchMode === "RCM" && (
                        <div className="generate-checklist-container">
                          <div className="title-and-generate-wrapper">
                            <h2 className="table-title-text">
                              RCM Generation History
                              {selectedRowsData.length > 0 && (
                                <span style={{ 
                                  marginLeft: "12px", 
                                  fontSize: "16px", 
                                  fontWeight: 400,
                                  color: "#666"
                                }}>
                                  ({selectedRowsData.length} selected)
                                </span>
                              )}
                            </h2>
                            <button
                          onClick={() => {
                            if (canShowUploadButton && selectedRowsData.length > 1) {
                              setIsRCMTitlePopupOpen(true);
                            }
                          }}
                          className="generate-checklist-button-new"
                          disabled={!canShowUploadButton || selectedRowsData.length <= 1}
                          title={
                            !canShowUploadButton
                              ? " RCM Generation feature is available only to users with Regulator Admin access. Please contact the Complieaze Administrator."
                              : ""
                          }
                          style={{
                            cursor:
                              !canShowUploadButton || selectedRowsData.length <= 1
                                ? "not-allowed"
                                : "pointer",
                            opacity: !canShowUploadButton ? 0.5 : 1,
                          }}
                        >
                          Generate Consolidated RCM
                        </button>

                          </div>
                        </div>
                      )}
                      <div style={{ height: 485, width: "78vw" }}>
                    
                        <DataGrid
                          rows={currentData}
                          columns={
                            hasRegulatorInList
                              ? searchMode === "DOCUMENT"
                                ? documentColumns
                                : rcmColumns
                              : documentColumns  
                          }
                          pageSize={rowsPerPage}
                          pagination={true}
                          paginationMode="server"
                          rowsPerPageOptions={[10, 20, 50, 100]}
                          rowCount={totalDataCount}
                          getRowId={(row) => row.rowId}
                          page={currentPage}
                          paginationModel={{ page: currentPage, pageSize: rowsPerPage }}
                          onPaginationModelChange={(model) => {
                            handlePaginationChange(model); 
                          }}
                            onPageChange={(newPage) => {
                            console.log("Page changed to:", newPage);
                            setCurrentPage(newPage);
                          }}
                            onPageSizeChange={(newPageSize) => {
                              setRowsPerPage(newPageSize);
                              setCurrentPage(0); 
                            }}

                            getRowHeight={() => 'auto'} 
                            sx={{
                              '& .MuiDataGrid-cell': {
                                padding: '8px',
                                alignItems: 'flex-start !important',  
                              },
                              '& .MuiDataGrid-row': {
                                maxHeight: 'none !important',  
                              },
                              '& .MuiDataGrid-columnHeaders': {
                                backgroundColor: '#f4f4f4',
                                '& .MuiDataGrid-columnHeaderTitle': {
                                  fontWeight: 'bold !important',
                                  fontSize: '16px !important',
                                },
                              },
                              '& .MuiDataGrid-selectedRowCount': {
                                display: 'none !important',
                              },
                            }}
                          // onRowClick={(params) => { }}
                            components={{
                              Toolbar: () => (
                                <CustomToolbar
                                  title=""
                                />
                              ),
                            }}
                        />
                      </div>
                    </div>
                  )}
                  {viewMode === "graph" && apiResponse.length > 0 && (
                    <div>
                      <div className="toggle-button-container">
                        <span className="toggle-label">2D</span>
                        <div className="toggle-button-wrapper">
                          <button
                            className={`toggle-button ${
                              dimension === "2D"
                                ? "toggle-left"
                                : "toggle-right"
                            }`}
                            onClick={toggleDimension}
                          >
                            <span className="toggle-button-slider"></span>
                          </button>
                        </div>
                        <span className="toggle-label">3D</span>
                      </div>
                      <div className="graph-container">
                        {dimension === "2D" ? (
                          <Plot
                            data={[
                              {
                                type: "scatter",
                                mode: "markers",
                                x: graphData.embeddings2D.map(
                                  (point) => point[0]
                                ),
                                y: graphData.embeddings2D.map(
                                  (point) => point[1]
                                ),
                                text: apiResponse.map((doc) => doc.title),
                                marker: { size: 4 },
                              },
                            ]}
                            layout={graphLayout2D}
                            style={{ width: "300px", height: "250px" }}
                            className="plotly-graph"
                          />
                        ) : (
                          <Plot
                            data={[
                              {
                                type: "scatter3d",
                                mode: "markers",
                                x: graphData.embeddings3D.map(
                                  (point) => point[0]
                                ),
                                y: graphData.embeddings3D.map(
                                  (point) => point[1]
                                ),
                                z: graphData.embeddings3D.map(
                                  (point) => point[2]
                                ),
                                text: apiResponse.map((doc) => doc.title),
                                marker: { size: 4 },
                              },
                            ]}
                            layout={graphLayout3D}
                            style={{ width: "300px", height: "250px" }}
                            className="plotly-graph"
                          />
                        )}
                      </div>
                    </div>
                  )}
                </div>
              </>
            )}
          </div>
          </div>
        </div>
      </div>
      {isSavingChat && (
        <div className="loader-containerr">
          <div className="loaderr"></div>
        </div>
      )}
      {/* Show Data Ingestion Popup */}
        {/* {showIngestionPopup && (
          <DataIngestionComponent onClose={() => setShowIngestionPopup(false)} />
      )} */}

      {/* Graph Progress Modal */}
      {showGraphProgressModal && (
        <div
          className="graph-progress-modal-overlay"
          onClick={() => setShowGraphProgressModal(false)}
        >
          <div
            className="graph-progress-modal-content"
            onClick={(e) => e.stopPropagation()}
          >
            <IconButton
              className="graph-progress-modal-close"
              onClick={() => setShowGraphProgressModal(false)}
            >
              <CloseIcon />
            </IconButton>
            <h2 className="graph-progress-modal-title">
              Graph Database Ingestion Progress
            </h2>
            <IngestionProgress modalMode={true} cachedGraphProgressData={cachedGraphProgress} />
          </div>
        </div>
      )}

      <ToastContainer
        position="top-center"
        autoClose={5000}
        hideProgressBar={false}
        newestOnTop={true}
        closeOnClick
        pauseOnHover
        draggable
      />

<DocumentViewerPopup
  open={popupOpen}
  onClose={() => setPopupOpen(false)}
  pdfUrl={selectedPdfUrl}
  isTranscript={searchMode === "RCM_for_Transcript"}
/>
    </div>
  );
};
export default ChatUI;