import { useEffect, useMemo, useRef, useState } from 'react';
import {
  AlignCenter,
  AlignJustify,
  AlignLeft,
  AlignRight,
  Bold,
  CalendarDays,
  Check,
  ChevronDown,
  Clock,
  Download,
  FileText,
  Highlighter,
  Home,
  Italic,
  Link2,
  List,
  ListOrdered,
  Loader2,
  Mail,
  Menu,
  Mic,
  Palette,
  Pen,
  Pin,
  Plus,
  Redo2,
  RotateCcw,
  Save,
  Shield,
  Smartphone,
  Sparkles,
  Square,
  Trash,
  Trash2,
  Type,
  Underline,
  Undo2,
  X,
  Zap,
} from 'lucide-react';

type View = 'home' | 'list' | 'edit' | 'contact' | 'about' | 'privacy' | 'trash';
type PaperMode = 'plain' | 'ruled' | 'a4';
type AlignMode = 'default' | 'left' | 'center' | 'right' | 'justify';

interface Note {
  id: string;
  title: string;
  content: string;
  timestamp: number;
  paperMode: PaperMode;
  alignMode: AlignMode;
  isPinned?: boolean;
  isDeleted?: boolean;
  hasPageBorder?: boolean;
}

interface PdfCacheEntry {
  noteId: string;
  noteTimestamp: number;
  fileName: string;
  dataUrl: string;
  createdAt: number;
  expiresAt: number;
}

interface ExportSpan {
  text: string;
  url?: string;
}

interface ExportPayload {
  title: string;
  lines: string[];
  richLines?: ExportSpan[][];
  text: string;
  fileName: string;
  exportedAt: string;
  paperMode?: PaperMode;
  hasPageBorder?: boolean;
}

interface AdSenseSlotProps {
  slot: string;
  format?: 'auto' | 'horizontal' | 'rectangle';
  label: string;
  className?: string;
}

interface InlineAdProps {
  client: string;
  slot: string;
  className?: string;
}

declare global {
  interface Window {
    adsbygoogle?: unknown[];
    SpeechRecognition?: typeof SpeechRecognition;
    webkitSpeechRecognition?: typeof SpeechRecognition;
  }
}

const NOTES_STORAGE_KEY = 'skynotes';
const PDF_CACHE_STORAGE_KEY = 'skynote-pdf-cache';
const PDF_CACHE_TTL = 20 * 60 * 1000;
const ADSENSE_CLIENT = 'ca-pub-8014545924257106';
const HOME_PAGE_AD_SLOT = '7915334568';
const INLINE_EDITOR_AD_CLIENT = 'ca-pub-8014545924257106';
const INLINE_EDITOR_AD_SLOT = '7915334568';
const WORDS = [
  'about', 'above', 'across', 'after', 'again', 'against', 'already', 'also', 'always', 'among',
  'another', 'answer', 'anyone', 'anything', 'around', 'because', 'before', 'being', 'below', 'between',
  'beyond', 'bring', 'build', 'business', 'called', 'change', 'children', 'comes', 'company', 'complete',
  'consider', 'continue', 'could', 'country', 'create', 'decided', 'describe', 'detail', 'development',
  'different', 'document', 'doing', 'during', 'early', 'either', 'enough', 'especially', 'every', 'example',
  'experience', 'family', 'finally', 'first', 'following', 'found', 'friend', 'general', 'given', 'going',
  'great', 'group', 'having', 'health', 'hello', 'however', 'human', 'important', 'include', 'increase',
  'information', 'instead', 'interest', 'itself', 'large', 'later', 'learn', 'leave', 'level', 'little',
  'local', 'long', 'looked', 'making', 'might', 'month', 'morning', 'moving', 'much', 'need', 'never',
  'night', 'nothing', 'number', 'often', 'once', 'only', 'other', 'over', 'people', 'place',
  'please', 'point', 'possible', 'power', 'probably', 'problem', 'process', 'provide', 'public', 'quite',
  'rather', 'really', 'reason', 'recently', 'remember', 'right', 'school', 'second', 'should', 'since',
  'small', 'social', 'some', 'something', 'sometimes', 'started', 'state', 'still', 'story', 'strong',
  'student', 'study', 'system', 'taken', 'their', 'there', 'these', 'think', 'those', 'three', 'through',
  'today', 'together', 'toward', 'under', 'understand', 'until', 'usually', 'very', 'water', 'where',
  'which', 'while', 'within', 'without', 'world', 'would', 'write', 'years', 'young', 'your',
  'ability', 'accept', 'access', 'account', 'action', 'actually', 'addition', 'address', 'administration',
  'affect', 'agency', 'allow', 'apply', 'area', 'available', 'avoid', 'away', 'background', 'basic',
  'better', 'black', 'body', 'book', 'both', 'break', 'care', 'carry', 'case', 'cause', 'central',
  'certain', 'charge', 'check', 'choice', 'clear', 'close', 'collection', 'community', 'condition',
  'connect', 'control', 'cost', 'cover', 'current', 'data', 'date', 'deal', 'decide', 'design',
  'direction', 'discussion', 'drive', 'edge', 'effect', 'effort', 'election', 'else', 'entire',
  'environment', 'establish', 'event', 'evidence', 'exactly', 'exist', 'expect', 'explain', 'face',
  'fact', 'field', 'figure', 'file', 'final', 'find', 'focus', 'force', 'form', 'forward', 'free',
  'front', 'full', 'function', 'future', 'game', 'give', 'goal', 'government', 'green', 'grow', 'hand',
  'happen', 'hard', 'help', 'high', 'hold', 'home', 'hope', 'hour', 'house', 'idea', 'identify',
  'image', 'impact', 'improve', 'individual', 'industry', 'involve', 'issue', 'item', 'keep', 'kind',
  'knowledge', 'lack', 'language', 'lead', 'least', 'line', 'list', 'live', 'loss', 'major', 'manage',
  'many', 'mean', 'measure', 'media', 'meet', 'member', 'message', 'method', 'mind', 'model', 'money',
  'move', 'name', 'nation', 'nature', 'network', 'next', 'note', 'notice', 'objective', 'offer',
  'open', 'opportunity', 'order', 'organization', 'original', 'outside', 'page', 'part', 'particular',
  'pass', 'past', 'pattern', 'perform', 'personal', 'physical', 'plan', 'policy', 'political', 'position',
  'present', 'price', 'program', 'project', 'push', 'quality', 'question', 'rate', 'reach', 'read',
  'real', 'reduce', 'remain', 'report', 'require', 'resource', 'response', 'result', 'return', 'role',
  'rule', 'same', 'save', 'section', 'select', 'sense', 'service', 'set', 'side', 'single', 'situation',
  'size', 'sound', 'source', 'speak', 'specific', 'stand', 'standard', 'step', 'structure', 'success',
  'support', 'sure', 'take', 'talk', 'task', 'term', 'test', 'text', 'that', 'then', 'time', 'title',
  'told', 'total', 'traditional', 'training', 'travel', 'true', 'turn', 'type', 'value', 'various',
  'view', 'visit', 'voice', 'week', 'well', 'what', 'when', 'whether', 'white', 'wide', 'will', 'window',
  'word', 'work', 'wrong', 'able', 'actual', 'add', 'age', 'air', 'and', 'any', 'are', 'ask', 'back',
  'bad', 'big', 'but', 'buy', 'can', 'car', 'come', 'did', 'dog', 'done', 'down', 'draw', 'each', 'end',
  'even', 'ever', 'eyes', 'far', 'few', 'four', 'from', 'get', 'got', 'has', 'have', 'hear', 'her', 'here',
  'him', 'his', 'how', 'into', 'just', 'know', 'last', 'left', 'let', 'life', 'like', 'look', 'made', 'make',
  'man', 'may', 'men', 'more', 'most', 'must', 'new', 'not', 'now', 'off', 'old', 'one', 'our', 'out', 'own',
  'put', 'say', 'see', 'she', 'show', 'six', 'than', 'the', 'them', 'they', 'this', 'too', 'two', 'use', 'was',
  'way', 'we', 'who', 'why', 'with', 'you',
];

interface TrieNode {
  [key: string]: TrieNode | true | undefined;
  $?: true;
}

const trie: TrieNode = {};

for (const word of WORDS) {
  let node: TrieNode = trie;

  for (const ch of word) {
    if (!node[ch] || node[ch] === true) {
      node[ch] = {};
    }

    node = node[ch] as TrieNode;
  }

  node.$ = true;
}

export function getSuggestion(prefix: string) {
  if (!prefix || prefix.length < 2) {
    return '';
  }

  const lower = prefix.toLowerCase();
  let node: TrieNode = trie;

  for (const ch of lower) {
    const nextNode = node[ch];

    if (!nextNode || nextNode === true) {
      return '';
    }

    node = nextNode as TrieNode;
  }

  const queue: Array<[TrieNode, string]> = [[node, '']];

  while (queue.length) {
    const current = queue.shift();

    if (!current) {
      break;
    }

    const [currentNode, suffix] = current;

    if (currentNode.$ === true) {
      return matchWordCase(lower + suffix, prefix);
    }

    for (const ch of Object.keys(currentNode).filter((key) => key !== '$').sort()) {
      const nextNode = currentNode[ch];

      if (nextNode && nextNode !== true) {
        queue.push([nextNode as TrieNode, suffix + ch]);
      }
    }
  }

  return '';
}

const FONT_SIZES = [
  { label: '8', value: '8' },
  { label: '9', value: '9' },
  { label: '10', value: '10' },
  { label: '11', value: '11' },
  { label: '12', value: '12' },
  { label: '14', value: '14' },
  { label: '16', value: '16' },
  { label: '18', value: '18' },
  { label: '20', value: '20' },
  { label: '22', value: '22' },
  { label: '24', value: '24' },
  { label: '28', value: '28' },
  { label: '36', value: '36' },
];

const PAPER_OPTIONS: Array<{
  label: string;
  value: PaperMode;
  subtitle: string;
  badge: string;
}> = [
  { label: 'White Page', value: 'plain', subtitle: 'Plain clean canvas', badge: 'White' },
  { label: 'Ruled Page', value: 'ruled', subtitle: 'Notebook lined paper', badge: 'Ruled' },
  { label: 'A4 Document', value: 'a4', subtitle: '210 × 297 mm with 1" margins', badge: 'A4' },
];

const TEXT_PALETTE: Array<{ name: string; value: string }> = [
  { name: 'Black', value: '#0f172a' },
  { name: 'Dark Slate', value: '#334155' },
  { name: 'Muted Gray', value: '#64748b' },
  { name: 'Sky Blue', value: '#0284c7' },
  { name: 'Royal Blue', value: '#2563eb' },
  { name: 'Indigo', value: '#4f46e5' },
  { name: 'Purple', value: '#9333ea' },
  { name: 'Emerald', value: '#059669' },
  { name: 'Forest Green', value: '#15803d' },
  { name: 'Amber', value: '#d97706' },
  { name: 'Orange', value: '#ea580c' },
  { name: 'Rose Red', value: '#e11d48' },
];

const HIGHLIGHT_PALETTE: Array<{ name: string; value: string }> = [
  { name: 'Yellow', value: '#fef08a' },
  { name: 'Lime', value: '#d9f99d' },
  { name: 'Green', value: '#bbf7d0' },
  { name: 'Sky Blue', value: '#bae6fd' },
  { name: 'Cyan', value: '#a5f3fc' },
  { name: 'Indigo', value: '#c7d2fe' },
  { name: 'Purple', value: '#e9d5ff' },
  { name: 'Pink', value: '#fbcfe8' },
  { name: 'Rose', value: '#fecdd3' },
  { name: 'Orange', value: '#fed7aa' },
  { name: 'Peach', value: '#ffedd5' },
  { name: 'Warm Gray', value: '#e2e8f0' },
];

function SkyLogo({ size = 'md', className = '' }: { size?: 'sm' | 'md' | 'lg'; className?: string }) {
  const containerClass =
    size === 'sm'
      ? 'h-7 w-7 rounded-[10px]'
      : size === 'lg'
        ? 'h-11 w-11 rounded-[16px]'
        : 'h-9 w-9 rounded-xl';

  const iconW = size === 'sm' ? 16 : size === 'lg' ? 24 : 20;

  return (
    <div
      className={`flex shrink-0 items-center justify-center bg-gradient-to-br from-sky-400 via-sky-500 to-sky-600 text-white shadow-md shadow-sky-500/25 ring-1 ring-white/40 ${containerClass} ${className}`}
    >
      <svg
        width={iconW}
        height={iconW}
        viewBox="0 0 24 24"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="drop-shadow-xs"
      >
        <path
          d="M6 3.5C4.89543 3.5 4 4.39543 4 5.5V19.5C4 20.6046 4.89543 21.5 6 21.5H18C19.1046 21.5 20 20.6046 20 19.5V8.5L15 3.5H6Z"
          fill="white"
        />
        <path
          d="M15 3.5V7C15 7.82843 15.6716 8.5 16.5 8.5H20"
          fill="#BAE6FD"
          stroke="#0284C7"
          strokeWidth="1"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <line x1="8" y1="12" x2="16" y2="12" stroke="#0284C7" strokeWidth="1.75" strokeLinecap="round" />
        <line x1="8" y1="15.5" x2="16" y2="15.5" stroke="#38BDF8" strokeWidth="1.75" strokeLinecap="round" />
        <line x1="8" y1="18.5" x2="13" y2="18.5" stroke="#38BDF8" strokeWidth="1.75" strokeLinecap="round" />
      </svg>
    </div>
  );
}

const createEmptyNote = (): Note => ({
  id: String(Date.now()),
  title: '',
  content: '',
  timestamp: Date.now(),
  paperMode: 'plain',
  alignMode: 'default',
  isPinned: false,
  isDeleted: false,
  hasPageBorder: false,
});

const execCommand = (command: string, value?: string) => {
  (document as Document & {
    execCommand: (commandName: string, showUi?: boolean, commandValue?: string) => boolean;
  }).execCommand(command, false, value);
};

const escapeHtml = (value: string) =>
  value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');

const toEditableHtml = (value: string) => {
  if (!value.trim()) {
    return '';
  }

  if (/<[a-z][\s\S]*>/i.test(value)) {
    return value;
  }

  return escapeHtml(value).replace(/\n/g, '<br>');
};

const htmlToText = (value: string) => {
  const container = document.createElement('div');
  container.innerHTML = value;
  return container.textContent?.replace(/\u00a0/g, ' ').trim() ?? '';
};

const normalizeHtml = (value: string) => {
  return htmlToText(value) ? value : '';
};

const normalizeExportLine = (value: string) =>
  value
    .replace(/[\u200B-\u200D\uFEFF]/g, '')
    .replace(/\u00a0/g, ' ')
    .replace(/[ \t]+/g, ' ')
    .trim();

const sanitizeForPdf = (value: string) => {
  return value
    .replace(/[\u200B-\u200D\uFEFF]/g, '')
    .replace(/\u00A0/g, ' ')
    .replace(/[•●◦▪▫]/g, '- ')
    .replace(/[“”]/g, '"')
    .replace(/[‘’]/g, "'")
    .replace(/[—–]/g, '-')
    .replace(/…/g, '...')
    .replace(/[^\x20-\x7E\xA0-\xFF\n\r\t]/g, ' ')
    .replace(/[ \t]+/g, ' ')
    .trim();
};

const getDetachedText = (node: Node) => {
  if (node.nodeType === Node.TEXT_NODE) {
    return node.textContent ?? '';
  }

  if (node.nodeType !== Node.ELEMENT_NODE) {
    return '';
  }

  const element = node as HTMLElement;
  return element.innerText || element.textContent || '';
};

const normalizeLinkUrl = (rawUrl: string): string => {
  const trimmed = rawUrl.trim();
  if (!trimmed || /^javascript:/i.test(trimmed)) {
    return '';
  }
  if (/^https?:\/\//i.test(trimmed)) {
    return trimmed;
  }
  if (/^www\./i.test(trimmed)) {
    return `https://${trimmed}`;
  }
  if (/^[a-z0-9.-]+\.[a-z]{2,}(\/.*)?$/i.test(trimmed)) {
    return `https://${trimmed}`;
  }
  return trimmed;
};

const splitTextWithUrls = (text: string): ExportSpan[] => {
  if (!text) return [];
  const urlRegex = /(https?:\/\/[^\s<]+|www\.[^\s<]+)/gi;
  const spans: ExportSpan[] = [];
  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = urlRegex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      spans.push({ text: text.slice(lastIndex, match.index) });
    }
    const matchedUrl = match[0];
    spans.push({
      text: matchedUrl,
      url: normalizeLinkUrl(matchedUrl),
    });
    lastIndex = urlRegex.lastIndex;
  }

  if (lastIndex < text.length) {
    spans.push({ text: text.slice(lastIndex) });
  }

  return spans.length > 0 ? spans : [{ text }];
};

const htmlToRichLines = (value: string): ExportSpan[][] => {
  if (!value.trim()) {
    return [];
  }

  const container = document.createElement('div');
  container.innerHTML = value;

  const lines: ExportSpan[][] = [];
  let currentLineSpans: ExportSpan[] = [];

  const flushLine = () => {
    const hasContent = currentLineSpans.some((span) => span.text.trim().length > 0);
    if (hasContent) {
      lines.push(currentLineSpans);
    } else if (lines.length > 0 && lines[lines.length - 1].length > 0) {
      lines.push([]);
    }
    currentLineSpans = [];
  };

  const processNode = (node: Node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      const raw = node.textContent ?? '';
      const parts = raw.split(/\n/);
      parts.forEach((part, index) => {
        if (index > 0) {
          flushLine();
        }
        if (part) {
          currentLineSpans.push(...splitTextWithUrls(part));
        }
      });
      return;
    }

    if (node.nodeType !== Node.ELEMENT_NODE) {
      return;
    }

    const element = node as HTMLElement;
    const tag = element.tagName;

    if (tag === 'BR') {
      flushLine();
      return;
    }

    if (tag === 'A') {
      const rawHref = element.getAttribute('href') || (element as HTMLAnchorElement).href || '';
      const cleanUrl = normalizeLinkUrl(rawHref);
      const text = element.textContent?.trim() || cleanUrl;
      if (text) {
        currentLineSpans.push({
          text,
          url: cleanUrl || undefined,
        });
      }
      return;
    }

    if (tag === 'LI') {
      const isOrdered = element.parentElement?.tagName === 'OL';
      const index = Array.from(element.parentElement?.children ?? []).indexOf(element) + 1;
      const bullet = isOrdered ? `${index}. ` : '- ';
      currentLineSpans.push({ text: bullet });
      element.childNodes.forEach(processNode);
      flushLine();
      return;
    }

    const isBlock = ['DIV', 'P', 'UL', 'OL', 'H1', 'H2', 'H3', 'H4', 'H5', 'H6', 'BLOCKQUOTE'].includes(tag);

    if (isBlock) {
      if (currentLineSpans.length > 0) {
        flushLine();
      }
      element.childNodes.forEach(processNode);
      flushLine();
      return;
    }

    element.childNodes.forEach(processNode);
  };

  container.childNodes.forEach(processNode);
  flushLine();

  return lines.filter((line, index, all) => {
    if (line.length > 0) return true;
    return index > 0 && all[index - 1].length > 0;
  });
};

const htmlToExportLines = (value: string): string[] => {
  const rich = htmlToRichLines(value);
  return rich.map((spans) => spans.map((s) => s.text).join(''));
};

const buildPdfFileName = (title: string) => {
  const safeTitle = title.replace(/[^a-z0-9]+/gi, '-').replace(/^-+|-+$/g, '').toLowerCase();
  return `${safeTitle || 'skynote-note'}.pdf`;
};

const normalizeAdSlot = (slot: string) => (/^\d+$/.test(slot) ? slot : HOME_PAGE_AD_SLOT);

const matchWordCase = (suggestion: string, fragment: string) => {
  if (fragment.toUpperCase() === fragment) {
    return suggestion.toUpperCase();
  }

  if (fragment[0] && fragment[0] === fragment[0].toUpperCase()) {
    return suggestion.charAt(0).toUpperCase() + suggestion.slice(1);
  }

  return suggestion;
};

const formatTimestamp = (timestamp: number) => {
  const date = new Date(timestamp);
  const today = new Date();
  const yesterday = new Date(today);
  yesterday.setDate(yesterday.getDate() - 1);

  if (date.toDateString() === today.toDateString()) {
    return date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
  }

  if (date.toDateString() === yesterday.toDateString()) {
    return 'Yesterday';
  }

  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
};

const getAlignClass = (alignMode: AlignMode) => {
  if (alignMode === 'center') {
    return 'text-center';
  }

  if (alignMode === 'right') {
    return 'text-right';
  }

  if (alignMode === 'justify') {
    return 'text-justify';
  }

  if (alignMode === 'left') {
    return 'text-left';
  }

  return '';
};

const getPaperEditorClass = (paperMode: PaperMode) => {
  if (paperMode === 'ruled') {
    return 'skynote-paper-ruled-editor';
  }

  if (paperMode === 'a4') {
    return 'skynote-paper-a4-editor';
  }

  return 'bg-white';
};

const placeCaretAtNodeEnd = (node: Node) => {
  const selection = window.getSelection();

  if (!selection) {
    return;
  }

  const range = document.createRange();
  range.selectNodeContents(node);
  range.collapse(false);
  selection.removeAllRanges();
  selection.addRange(range);
};

const getLastTextNode = (node: Node | null): Text | null => {
  if (!node) {
    return null;
  }

  if (node.nodeType === Node.TEXT_NODE) {
    return node as Text;
  }

  const children = Array.from(node.childNodes);

  for (let index = children.length - 1; index >= 0; index -= 1) {
    const match = getLastTextNode(children[index]);

    if (match) {
      return match;
    }
  }

  return null;
};

interface PrefixMatch {
  prefix: string;
  textNode: Text;
  offset: number;
}

const getWordPrefixAtSelection = (
  editor: HTMLElement,
  selection: Selection | null
): PrefixMatch | null => {
  if (!selection || !selection.rangeCount || !selection.isCollapsed) {
    return null;
  }

  const range = selection.getRangeAt(0);

  if (!editor.contains(range.startContainer)) {
    return null;
  }

  let textNode: Text | null = null;
  let offset = 0;

  if (range.startContainer.nodeType === Node.TEXT_NODE) {
    textNode = range.startContainer as Text;
    offset = range.startOffset;
  } else {
    const element = range.startContainer as HTMLElement;
    const previousNode = element.childNodes[range.startOffset - 1] ?? null;
    textNode = getLastTextNode(previousNode);
    offset = textNode?.textContent?.length ?? 0;
  }

  if (!textNode) {
    return null;
  }

  const beforeCaret = (textNode.textContent ?? '').slice(0, offset);
  const match = beforeCaret.match(/([A-Za-z][A-Za-z'-]{1,})$/);

  if (!match) {
    return null;
  }

  return {
    prefix: match[1],
    textNode,
    offset,
  };
};

const getCaretPixelPosition = (
  textNode: Text,
  offset: number
): { x: number; y: number; height: number } | null => {
  try {
    const range = document.createRange();
    const start = Math.max(0, offset - 1);
    range.setStart(textNode, start);
    range.setEnd(textNode, offset);
    const rect = range.getBoundingClientRect();
    if (rect && (rect.width > 0 || rect.height > 0 || rect.top > 0)) {
      return {
        x: rect.right,
        y: rect.bottom,
        height: rect.height || 24,
      };
    }
  } catch {
    // ignore
  }

  try {
    const sel = window.getSelection();
    if (sel && sel.rangeCount > 0) {
      const rect = sel.getRangeAt(0).getBoundingClientRect();
      if (rect && (rect.top > 0 || rect.left > 0)) {
        return {
          x: rect.right,
          y: rect.bottom,
          height: rect.height || 24,
        };
      }
    }
  } catch {
    // ignore
  }

  return null;
};

const getTitleWordPrefix = (input: HTMLInputElement): { prefix: string; offset: number } | null => {
  const cursor = input.selectionStart ?? input.value.length;
  const beforeCaret = input.value.slice(0, cursor);
  const match = beforeCaret.match(/([A-Za-z][A-Za-z'-]{1,})$/);
  if (!match) return null;
  return {
    prefix: match[1],
    offset: cursor,
  };
};

const getTitleCaretPixelPosition = (
  input: HTMLInputElement,
  offset: number
): { x: number; y: number; height: number } | null => {
  try {
    const inputRect = input.getBoundingClientRect();
    const textBefore = input.value.slice(0, offset);

    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    let textWidth = 0;
    if (ctx) {
      const style = window.getComputedStyle(input);
      ctx.font = `${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
      textWidth = ctx.measureText(textBefore).width;
    }

    const scrollLeft = input.scrollLeft || 0;
    const x = Math.min(inputRect.left + textWidth - scrollLeft, inputRect.right - 20);

    return {
      x,
      y: inputRect.bottom,
      height: inputRect.height || 36,
    };
  } catch {
    return null;
  }
};

const clampSuggestionCoords = (
  raw: { x: number; y: number; height: number }
): { x: number; y: number } => {
  const tooltipWidth = 170;
  const tooltipHeight = 36;
  const viewportWidth = window.innerWidth;
  const viewportHeight = window.innerHeight;

  let x = raw.x + 4;
  let y = raw.y + 4;

  if (x + tooltipWidth > viewportWidth - 12) {
    x = Math.max(12, viewportWidth - tooltipWidth - 12);
  }

  if (y + tooltipHeight > viewportHeight - 12) {
    y = Math.max(12, raw.y - raw.height - tooltipHeight - 4);
  }

  return { x, y };
};

const sortNotes = (items: Note[]): Note[] =>
  [...items].sort((first, second) => {
    if (first.isPinned && !second.isPinned) return -1;
    if (!first.isPinned && second.isPinned) return 1;
    return second.timestamp - first.timestamp;
  });

const THIRTY_DAYS_MS = 30 * 24 * 60 * 60 * 1000;

const getInitialView = (): View => {
  if (typeof window === 'undefined') {
    return 'home';
  }

  const path = window.location.pathname.replace(/^\/+|\/+$/g, '').toLowerCase();
  if (['home', 'list', 'edit', 'contact', 'about', 'privacy', 'trash'].includes(path)) {
    return path as View;
  }

  const hash = window.location.hash.replace(/^#\/?/, '').toLowerCase();
  if (['home', 'list', 'edit', 'contact', 'about', 'privacy', 'trash'].includes(hash)) {
    return hash as View;
  }

  return 'home';
};

const getNotesFromStorage = () => {
  const saved = localStorage.getItem(NOTES_STORAGE_KEY);

  if (!saved) {
    return [] as Note[];
  }

  try {
    const parsed = JSON.parse(saved) as Array<Partial<Note>>;
    const now = Date.now();
    const mapped = parsed
      .filter((note) => {
        // Automatically prune notes in trash older than 30 days
        if (note.isDeleted && now - Number(note.timestamp ?? now) > THIRTY_DAYS_MS) {
          return false;
        }
        return true;
      })
      .map((note, index): Note => ({
        id: String(note.id ?? `${Date.now()}-${index}`),
        title: String(note.title ?? ''),
        content: toEditableHtml(String(note.content ?? '')),
        timestamp: Number(note.timestamp ?? Date.now()),
        paperMode: note.paperMode === 'ruled' ? 'ruled' : note.paperMode === 'a4' ? 'a4' : 'plain',
        alignMode:
          note.alignMode === 'left' ||
          note.alignMode === 'center' ||
          note.alignMode === 'right' ||
          note.alignMode === 'justify'
            ? note.alignMode
            : 'default',
        isPinned: Boolean(note.isPinned),
        isDeleted: Boolean(note.isDeleted),
        hasPageBorder: Boolean(note.hasPageBorder),
      }));
    return sortNotes(mapped);
  } catch (error) {
    console.error('Failed to load notes:', error);
    return [];
  }
};

const readPdfCache = () => {
  const saved = localStorage.getItem(PDF_CACHE_STORAGE_KEY);

  if (!saved) {
    return {} as Record<string, PdfCacheEntry>;
  }

  try {
    return JSON.parse(saved) as Record<string, PdfCacheEntry>;
  } catch (error) {
    console.error('Failed to read PDF cache:', error);
    return {} as Record<string, PdfCacheEntry>;
  }
};

const writePdfCache = (cache: Record<string, PdfCacheEntry>) => {
  try {
    localStorage.setItem(PDF_CACHE_STORAGE_KEY, JSON.stringify(cache));
  } catch (error) {
    console.warn('Failed to write PDF cache to localStorage (quota exceeded?):', error);
    try {
      localStorage.removeItem(PDF_CACHE_STORAGE_KEY);
    } catch {
      // ignore
    }
  }
};

const prunePdfCache = () => {
  const cache = readPdfCache();
  const now = Date.now();
  const nextCache = Object.fromEntries(Object.entries(cache).filter(([, value]) => value.expiresAt > now));
  writePdfCache(nextCache);
  return nextCache;
};

const dataUrlToBlob = (dataUrl: string) => {
  const parts = dataUrl.split(',');
  const mime = parts[0]?.match(/:(.*?);/)?.[1] ?? 'application/pdf';
  const bytes = atob(parts[1] ?? '');
  const array = new Uint8Array(bytes.length);

  for (let index = 0; index < bytes.length; index += 1) {
    array[index] = bytes.charCodeAt(index);
  }

  return new Blob([array], { type: mime });
};

const blobToDataUrl = (blob: Blob) =>
  new Promise<string>((resolve, reject) => {
    const reader = new FileReader();
    reader.onloadend = () => {
      if (typeof reader.result === 'string') {
        resolve(reader.result);
        return;
      }

      reject(new Error('Could not encode PDF file.'));
    };
    reader.onerror = () => reject(reader.error ?? new Error('Could not encode PDF file.'));
    reader.readAsDataURL(blob);
  });

const triggerBlobDownload = (blob: Blob, fileName: string) => {
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = objectUrl;
  link.download = fileName;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
};

const createExportPayload = (note: Pick<Note, 'title' | 'content' | 'timestamp' | 'paperMode' | 'hasPageBorder'>): ExportPayload => {
  const title = note.title.trim() || 'Untitled Note';
  const richLines = htmlToRichLines(note.content);
  const lines = richLines.map((spans) => spans.map((s) => s.text).join(''));
  const text = lines.join('\n');

  return {
    title,
    lines,
    richLines,
    text,
    fileName: buildPdfFileName(title),
    exportedAt: new Date(note.timestamp).toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
    }),
    paperMode: note.paperMode,
    hasPageBorder: note.hasPageBorder,
  };
};

const createPdfBlob = async (payload: ExportPayload) => {
  const jsPdfModule = await import('jspdf');
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const JsPdfConstructor: any =
    (jsPdfModule as any).jsPDF ||
    (jsPdfModule as any).default ||
    jsPdfModule;

  const pdf = new JsPdfConstructor({ unit: 'pt', format: 'a4' });
  const pageWidth = pdf.internal.pageSize.getWidth();
  const pageHeight = pdf.internal.pageSize.getHeight();
  const margin = payload.paperMode === 'a4' ? 54 : 42;
  const contentWidth = pageWidth - margin * 2;
  let cursorY = 58;

  const drawPageBorder = () => {
    if (payload.hasPageBorder) {
      pdf.setDrawColor(71, 85, 105);
      pdf.setLineWidth(1.5);
      pdf.rect(24, 24, pageWidth - 48, pageHeight - 48);
    }
  };

  drawPageBorder();

  const ensureSpace = (height: number) => {
    if (cursorY + height <= pageHeight - margin) {
      return;
    }

    pdf.addPage();
    drawPageBorder();
    cursorY = 54;
  };

  const safeTitle = sanitizeForPdf(payload.title || 'Untitled Note') || 'Untitled Note';
  pdf.setFont('helvetica', 'bold');
  pdf.setFontSize(22);
  try {
    const titleLines = pdf.splitTextToSize(safeTitle, contentWidth);
    ensureSpace(titleLines.length * 28);
    pdf.text(titleLines, margin, cursorY);
    cursorY += titleLines.length * 28;
  } catch {
    const asciiTitle = safeTitle.replace(/[^\x20-\x7E]/g, '') || 'Untitled Note';
    const fallbackTitleLines = pdf.splitTextToSize(asciiTitle, contentWidth);
    ensureSpace(fallbackTitleLines.length * 28);
    pdf.text(fallbackTitleLines, margin, cursorY);
    cursorY += fallbackTitleLines.length * 28;
  }

  pdf.setFont('helvetica', 'normal');
  pdf.setFontSize(11);
  pdf.setTextColor(100, 116, 139);
  ensureSpace(22);
  pdf.text(sanitizeForPdf(`Saved from SkyNotes | ${payload.exportedAt}`), margin, cursorY);
  cursorY += 28;

  pdf.setTextColor(15, 23, 42);
  pdf.setFontSize(13);

  const richLines =
    payload.richLines && payload.richLines.length > 0
      ? payload.richLines
      : payload.lines.length > 0
      ? payload.lines.map((l) => [{ text: l }])
      : [[{ text: 'No content added yet.' }]];

  richLines.forEach((spans) => {
    if (spans.length === 0 || (spans.length === 1 && !spans[0].text.trim())) {
      ensureSpace(16);
      cursorY += 16;
      return;
    }

    const tokens: Array<{ text: string; url?: string }> = [];
    spans.forEach((span) => {
      const sanitized = sanitizeForPdf(span.text);
      if (!sanitized) return;

      const parts = sanitized.match(/\S+|\s+/g) || [sanitized];
      parts.forEach((part) => {
        tokens.push({
          text: part,
          url: span.url,
        });
      });
    });

    if (tokens.length === 0) {
      ensureSpace(16);
      cursorY += 16;
      return;
    }

    const wrappedLines: Array<Array<{ text: string; url?: string }>> = [];
    let currentLine: Array<{ text: string; url?: string }> = [];
    let currentLineWidth = 0;

    tokens.forEach((token) => {
      let tokenWidth = 0;
      try {
        tokenWidth = pdf.getTextWidth(token.text);
      } catch {
        tokenWidth = token.text.length * 7.5;
      }

      if (currentLineWidth + tokenWidth > contentWidth && currentLine.length > 0) {
        wrappedLines.push(currentLine);
        if (token.text.trim() === '') {
          currentLine = [];
          currentLineWidth = 0;
        } else {
          currentLine = [token];
          currentLineWidth = tokenWidth;
        }
      } else {
        currentLine.push(token);
        currentLineWidth += tokenWidth;
      }
    });

    if (currentLine.length > 0) {
      wrappedLines.push(currentLine);
    }

    wrappedLines.forEach((lineTokens) => {
      ensureSpace(20);
      let currentX = margin;

      lineTokens.forEach((token) => {
        let tokenWidth = 0;
        try {
          tokenWidth = pdf.getTextWidth(token.text);
        } catch {
          tokenWidth = token.text.length * 7.5;
        }

        if (token.url) {
          pdf.setTextColor(2, 132, 199);
          pdf.setFont('helvetica', 'normal');

          try {
            pdf.text(token.text, currentX, cursorY);
          } catch {
            const asciiOnly = token.text.replace(/[^\x20-\x7E]/g, '');
            if (asciiOnly) pdf.text(asciiOnly, currentX, cursorY);
          }

          try {
            pdf.setDrawColor(2, 132, 199);
            pdf.setLineWidth(0.6);
            pdf.line(currentX, cursorY + 1.5, currentX + tokenWidth, cursorY + 1.5);
          } catch {
            // ignore line draw
          }

          try {
            if (typeof (pdf as any).link === 'function') {
              (pdf as any).link(currentX, cursorY - 11, Math.max(tokenWidth, 8), 14, { url: token.url });
            } else if (typeof (pdf as any).textWithLink === 'function') {
              (pdf as any).textWithLink(token.text, currentX, cursorY, { url: token.url });
            }
          } catch (linkErr) {
            console.warn('PDF link annotation error:', linkErr);
          }
        } else {
          pdf.setTextColor(15, 23, 42);
          pdf.setFont('helvetica', 'normal');

          try {
            pdf.text(token.text, currentX, cursorY);
          } catch {
            const asciiOnly = token.text.replace(/[^\x20-\x7E]/g, '');
            if (asciiOnly) pdf.text(asciiOnly, currentX, cursorY);
          }
        }

        currentX += tokenWidth;
      });

      cursorY += 19;
    });
  });

  return pdf.output('blob');
};

function AdSenseSlot({ slot, format = 'auto', label, className = '' }: AdSenseSlotProps) {
  const slotRef = useRef<HTMLDivElement>(null);
  const normalizedSlot = normalizeAdSlot(slot);
  const isConfigured = ADSENSE_CLIENT.trim().length > 0 && /^\d+$/.test(normalizedSlot);

  useEffect(() => {
    if (!isConfigured || !slotRef.current) {
      return;
    }

    const initTimer = setTimeout(() => {
      const doInit = () => {
      const scriptSelector = 'script[data-skynote-adsense="true"]';
      const requestAd = () => {
        const adElement = slotRef.current?.querySelector('ins.adsbygoogle');

        if (!adElement || adElement.getAttribute('data-adsbygoogle-status')) {
          return;
        }

        try {
          window.adsbygoogle = window.adsbygoogle || [];
          window.adsbygoogle.push({});
        } catch (error) {
          console.error('AdSense slot failed to render:', error);
        }
      };

      let script = document.querySelector<HTMLScriptElement>(scriptSelector);

      if (!script) {
        script = document.createElement('script');
        script.async = true;
        script.src = `https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${ADSENSE_CLIENT}`;
        script.crossOrigin = 'anonymous';
        script.dataset.skynoteAdsense = 'true';
        document.head.appendChild(script);
      }

      if (window.adsbygoogle) {
        requestAd();
        return;
      }

      script.addEventListener('load', requestAd, { once: true });
      };
      if ('requestIdleCallback' in window) {
        window.requestIdleCallback(doInit);
      } else {
        doInit();
      }
    }, 3500);

    return () => clearTimeout(initTimer);
  }, [isConfigured, normalizedSlot]);

  return (
    <div
      ref={slotRef}
      className={`overflow-hidden rounded-[24px] border border-sky-100 bg-white/95 p-3 shadow-sm ${className}`}
      aria-label={label}
    >
      <div className="mb-2 flex items-center justify-between gap-2 text-[11px] font-semibold uppercase tracking-[0.2em] text-sky-500">
        <span>{label}</span>
        <span className="rounded-full bg-sky-50 px-2 py-1 text-[10px] text-slate-500">Ad</span>
      </div>

      {isConfigured ? (
        <ins
          className="adsbygoogle block min-h-[90px] w-full overflow-hidden rounded-2xl bg-sky-50/70"
          style={{ display: 'block', minHeight: '90px' }}
          data-ad-client={ADSENSE_CLIENT}
          data-ad-slot={normalizedSlot}
          data-ad-format={format}
          data-full-width-responsive="true"
        />
      ) : (
        <div className="flex min-h-[90px] items-center justify-center rounded-2xl border border-dashed border-sky-200 bg-[linear-gradient(135deg,#f0f9ff,#ffffff)] px-4 text-center text-sm leading-6 text-slate-500">
          Ad placeholder - Slot: <code>{normalizedSlot}</code>
        </div>
      )}
    </div>
  );
}

function InlineAd({ client, slot, className = '' }: InlineAdProps) {
  const adRef = useRef<HTMLDivElement>(null);
  const normalizedSlot = normalizeAdSlot(slot);

  useEffect(() => {
    if (!adRef.current) {
      return;
    }

    const initTimer = setTimeout(() => {
      const doInit = () => {
      const scriptSelector = `script[data-inline-adsense-client="${client}"]`;
    const pushAd = () => {
      const adElement = adRef.current?.querySelector('ins.adsbygoogle');

      if (!adElement || adElement.getAttribute('data-adsbygoogle-status')) {
        return;
      }

      try {
        window.adsbygoogle = window.adsbygoogle || [];
        window.adsbygoogle.push({});
      } catch (error) {
        console.error('Inline AdSense slot failed to render:', error);
      }
    };

    let script = document.querySelector<HTMLScriptElement>(scriptSelector);

    if (!script) {
      script = document.createElement('script');
      script.async = true;
      script.src = `https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${client}`;
      script.crossOrigin = 'anonymous';
      script.dataset.inlineAdsenseClient = client;
      document.head.appendChild(script);
    }

    if (window.adsbygoogle) {
        pushAd();
        return;
      }

      script.addEventListener('load', pushAd, { once: true });
      };
      if ('requestIdleCallback' in window) {
        window.requestIdleCallback(doInit);
      } else {
        doInit();
      }
    }, 3500);

    return () => clearTimeout(initTimer);
  }, [client, slot]);

  return (
    <div className={className} ref={adRef}>
      <ins
        className="adsbygoogle"
        style={{ display: 'block', minHeight: '90px' }}
        data-ad-client={client}
        data-ad-slot={normalizedSlot}
        data-ad-format="auto"
        data-full-width-responsive="true"
      />
    </div>
  );
}

export function App() {
  const [notes, setNotes] = useState<Note[]>([]);
  const [view, setView] = useState<View>(getInitialView);
  const [inlineSuggestionSuffix, setInlineSuggestionSuffix] = useState('');
  const [suggestionCoords, setSuggestionCoords] = useState<{ x: number; y: number } | null>(null);
  const suggestionPrefixRef = useRef('');
  const suggestionTargetRef = useRef<'title' | 'content'>('content');

  const clearInlineSuggestion = () => {
    suggestionPrefixRef.current = '';
    setInlineSuggestionSuffix('');
    setSuggestionCoords(null);
  };

  const updateInlineSuggestion = () => {
    if (document.activeElement === titleInputRef.current && titleInputRef.current) {
      const match = getTitleWordPrefix(titleInputRef.current);
      if (!match || match.prefix.length < 2) {
        clearInlineSuggestion();
        return;
      }
      const suggestion = getSuggestion(match.prefix);
      if (!suggestion || suggestion.toLowerCase() === match.prefix.toLowerCase()) {
        clearInlineSuggestion();
        return;
      }
      const coords = getTitleCaretPixelPosition(titleInputRef.current, match.offset);
      if (!coords) {
        clearInlineSuggestion();
        return;
      }
      suggestionTargetRef.current = 'title';
      suggestionPrefixRef.current = match.prefix;
      setSuggestionCoords(clampSuggestionCoords(coords));
      setInlineSuggestionSuffix(suggestion.slice(match.prefix.length));
      return;
    }

    const editor = editorRef.current;
    if (!editor) {
      clearInlineSuggestion();
      return;
    }

    const match = getWordPrefixAtSelection(editor, window.getSelection());
    if (!match || match.prefix.length < 2) {
      clearInlineSuggestion();
      return;
    }

    const suggestion = getSuggestion(match.prefix);
    if (!suggestion || suggestion.toLowerCase() === match.prefix.toLowerCase()) {
      clearInlineSuggestion();
      return;
    }

    const coords = getCaretPixelPosition(match.textNode, match.offset);
    if (!coords) {
      clearInlineSuggestion();
      return;
    }

    suggestionTargetRef.current = 'content';
    suggestionPrefixRef.current = match.prefix;
    setSuggestionCoords(clampSuggestionCoords(coords));
    setInlineSuggestionSuffix(suggestion.slice(match.prefix.length));
  };

  const acceptInlineSuggestion = () => {
    if (!inlineSuggestionSuffix) {
      return;
    }

    if (suggestionTargetRef.current === 'title') {
      const input = titleInputRef.current;
      if (input) {
        const start = input.selectionStart ?? input.value.length;
        const end = input.selectionEnd ?? input.value.length;
        const currentVal = input.value;
        const nextVal =
          currentVal.substring(0, start) + `${inlineSuggestionSuffix} ` + currentVal.substring(end);
        const cappedVal = nextVal.slice(0, 100);
        setTitle(cappedVal);
        setSaveState('unsaved');
        window.requestAnimationFrame(() => {
          const nextCursor = Math.min(start + inlineSuggestionSuffix.length + 1, 100);
          input.setSelectionRange(nextCursor, nextCursor);
          input.focus();
        });
      }
    } else {
      restoreSelection();
      execCommand('insertText', `${inlineSuggestionSuffix} `);
      syncEditorState();
    }

    clearInlineSuggestion();
  };

  useEffect(() => {
    if (!inlineSuggestionSuffix) return;

    const handleScrollOrResize = () => {
      window.requestAnimationFrame(updateInlineSuggestion);
    };

    window.addEventListener('scroll', handleScrollOrResize, { passive: true });
    window.addEventListener('resize', handleScrollOrResize, { passive: true });

    return () => {
      window.removeEventListener('scroll', handleScrollOrResize);
      window.removeEventListener('resize', handleScrollOrResize);
    };
  }, [inlineSuggestionSuffix]);

  const [currentNote, setCurrentNote] = useState<Note | null>(null);
  const [title, setTitle] = useState('');
  const [draftHtml, setDraftHtml] = useState('');
  const [paperMode, setPaperMode] = useState<PaperMode>('plain');
  const [alignMode, setAlignMode] = useState<AlignMode>('default');
  const [hasPageBorder, setHasPageBorder] = useState(false);
  const [fontSizeValue, setFontSizeValue] = useState('12');
  const [textColor, setTextColor] = useState('#0f172a');
  const [highlightColor, setHighlightColor] = useState('#fff2a8');
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [isExportModalOpen, setIsExportModalOpen] = useState(false);
  const [isLinkModalOpen, setIsLinkModalOpen] = useState(false);
  const [linkUrlInput, setLinkUrlInput] = useState('');
  const [linkTextInput, setLinkTextInput] = useState('');
  const [isDateModalOpen, setIsDateModalOpen] = useState(false);
  const [isDateHoverOpen, setIsDateHoverOpen] = useState(false);
  const [isPaperHoverOpen, setIsPaperHoverOpen] = useState(false);
  const [isTextColorOpen, setIsTextColorOpen] = useState(false);
  const [isHighlightColorOpen, setIsHighlightColorOpen] = useState(false);
  const [selectedDateInput, setSelectedDateInput] = useState('');
  const [selectedTimeInput, setSelectedTimeInput] = useState('');
  const [includeTimeInStamp, setIncludeTimeInStamp] = useState(true);
  const [updateNoteDateAlso, setUpdateNoteDateAlso] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [isExportBusy, setIsExportBusy] = useState(false);
  const [exportMessage, setExportMessage] = useState('');
  const [saveState, setSaveState] = useState<'saved' | 'saving' | 'unsaved'>('saved');
  const [editorSeed, setEditorSeed] = useState(0);
  const [contactName, setContactName] = useState('');
  const [contactEmail, setContactEmail] = useState('');
  const [contactMessage, setContactMessage] = useState('');
  const [isContactSending, setIsContactSending] = useState(false);
  const [contactStatus, setContactStatus] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const editorRef = useRef<HTMLDivElement>(null);
  const editorCanvasRef = useRef<HTMLDivElement>(null);
  const isEditorTypingRef = useRef(false);
  const savedRangeRef = useRef<Range | null>(null);
  const [isListening, setIsListening] = useState(false);
  const lastVoiceTargetRef = useRef<'title' | 'content'>('title');
  const titleInputRef = useRef<HTMLInputElement>(null);
  const recognitionRef = useRef<SpeechRecognition | null>(null);
  const dateHoverTimeoutRef = useRef<number | null>(null);
  const dateGroupRef = useRef<HTMLDivElement>(null);
  const paperHoverTimeoutRef = useRef<number | null>(null);
  const paperGroupRef = useRef<HTMLDivElement>(null);
  const textColorHoverTimeoutRef = useRef<number | null>(null);
  const textColorGroupRef = useRef<HTMLDivElement>(null);
  const highlightHoverTimeoutRef = useRef<number | null>(null);
  const highlightGroupRef = useRef<HTMLDivElement>(null);

  const navigateTo = (nextView: View, replace = false) => {
    setView(nextView);
    setIsSidebarOpen(false);
    setIsExportModalOpen(false);
    setIsLinkModalOpen(false);
    setIsDateModalOpen(false);
    setIsDateHoverOpen(false);
    setIsPaperHoverOpen(false);
    setIsTextColorOpen(false);
    setIsHighlightColorOpen(false);

    if (nextView !== 'edit' && recognitionRef.current) {
      recognitionRef.current.stop();
    }

    if (dateHoverTimeoutRef.current) {
      clearTimeout(dateHoverTimeoutRef.current);
      dateHoverTimeoutRef.current = null;
    }
    if (paperHoverTimeoutRef.current) {
      clearTimeout(paperHoverTimeoutRef.current);
      paperHoverTimeoutRef.current = null;
    }
    if (textColorHoverTimeoutRef.current) {
      clearTimeout(textColorHoverTimeoutRef.current);
      textColorHoverTimeoutRef.current = null;
    }
    if (highlightHoverTimeoutRef.current) {
      clearTimeout(highlightHoverTimeoutRef.current);
      highlightHoverTimeoutRef.current = null;
    }

    try {
      const targetPath = nextView === 'home' ? '/' : `/${nextView}`;
      if (window.location.pathname !== targetPath) {
        if (replace) {
          window.history.replaceState({ view: nextView }, '', targetPath);
        } else {
          window.history.pushState({ view: nextView }, '', targetPath);
        }
      }
    } catch {
      // ignore history API errors
    }
  };

  useEffect(() => {
    if (!isDateHoverOpen && !isPaperHoverOpen && !isTextColorOpen && !isHighlightColorOpen) return;

    const handleClickOutside = (event: MouseEvent | TouchEvent) => {
      const target = event.target as Node;
      if (isDateHoverOpen && dateGroupRef.current && !dateGroupRef.current.contains(target)) {
        setIsDateHoverOpen(false);
      }
      if (isPaperHoverOpen && paperGroupRef.current && !paperGroupRef.current.contains(target)) {
        setIsPaperHoverOpen(false);
      }
      if (isTextColorOpen && textColorGroupRef.current && !textColorGroupRef.current.contains(target)) {
        setIsTextColorOpen(false);
      }
      if (isHighlightColorOpen && highlightGroupRef.current && !highlightGroupRef.current.contains(target)) {
        setIsHighlightColorOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('touchstart', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('touchstart', handleClickOutside);
    };
  }, [isDateHoverOpen, isPaperHoverOpen, isTextColorOpen, isHighlightColorOpen]);

  useEffect(() => {
    const handlePopState = (event: PopStateEvent) => {
      const stateView = event.state?.view as View | undefined;
      if (stateView) {
        setView(stateView);
      } else {
        setView(getInitialView());
      }
      setIsSidebarOpen(false);
      setIsExportModalOpen(false);
    };

    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  useEffect(() => {
    const initial = getInitialView();
    try {
      const currentPath = initial === 'home' ? '/' : `/${initial}`;
      window.history.replaceState({ view: initial }, '', currentPath);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    setNotes(getNotesFromStorage());
    prunePdfCache();
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem(NOTES_STORAGE_KEY, JSON.stringify(notes));
    } catch (error) {
      console.error('Failed to save notes to localStorage:', error);
    }
  }, [notes]);

  useEffect(() => {
    if (view === 'edit' && editorRef.current) {
      editorRef.current.innerHTML = draftHtml;
      editorRef.current.focus();
    }
  }, [view, editorSeed]);

  useEffect(() => {
    execCommand('styleWithCSS', 'true');
  }, []);

  const captureSelection = () => {
    const selection = window.getSelection();

    if (!selection || selection.rangeCount === 0 || !editorRef.current) {
      return;
    }

    const range = selection.getRangeAt(0);

    if (editorRef.current.contains(range.commonAncestorContainer)) {
      savedRangeRef.current = range.cloneRange();

      try {
        let node: HTMLElement | null =
          range.commonAncestorContainer.nodeType === Node.TEXT_NODE
            ? range.commonAncestorContainer.parentElement
            : (range.commonAncestorContainer as HTMLElement);
        while (node && node !== editorRef.current) {
          const fontSizeStyle = node.style?.fontSize;
          if (fontSizeStyle && fontSizeStyle.endsWith('pt')) {
            const ptVal = fontSizeStyle.replace('pt', '').trim();
            if (FONT_SIZES.some((s) => s.value === ptVal)) {
              setFontSizeValue(ptVal);
              break;
            }
          }
          node = node.parentElement;
        }
      } catch {
        // ignore
      }
    }
  };

  const restoreSelection = () => {
    const selection = window.getSelection();

    if (!selection || !editorRef.current) {
      return;
    }

    if (
      selection.rangeCount > 0 &&
      editorRef.current.contains(selection.getRangeAt(0).commonAncestorContainer)
    ) {
      editorRef.current.focus();
      return;
    }

    editorRef.current.focus();

    if (savedRangeRef.current) {
      selection.removeAllRanges();
      selection.addRange(savedRangeRef.current);
    }
  };

  const currentPlainText = useMemo(() => htmlToText(draftHtml), [draftHtml]);

  const syncEditorState = () => {
    const nextHtml = normalizeHtml(editorRef.current?.innerHTML ?? '');
    setDraftHtml(nextHtml);
    captureSelection();
  };

  const resetEditorState = () => {
    if (recognitionRef.current) {
      recognitionRef.current.stop();
    }
    lastVoiceTargetRef.current = 'title';
    setCurrentNote(null);
    setTitle('');
    setDraftHtml('');
    setPaperMode('plain');
    setAlignMode('default');
    setHasPageBorder(false);
    setFontSizeValue('12');
    setTextColor('#0f172a');
    setHighlightColor('#fff2a8');
    savedRangeRef.current = null;
    clearInlineSuggestion();
  };

  const openEditorWithNote = (note: Note) => {
    if (recognitionRef.current) {
      recognitionRef.current.stop();
    }
    lastVoiceTargetRef.current = 'title';
    setCurrentNote(note);
    setTitle(note.title);
    setDraftHtml(note.content);
    setPaperMode(note.paperMode);
    setAlignMode(note.alignMode);
    setHasPageBorder(Boolean(note.hasPageBorder));
    setFontSizeValue('12');
    setExportMessage('');
    navigateTo('edit');
    clearInlineSuggestion();
    setSaveState('saved');
    setEditorSeed((value) => value + 1);
  };

  const createNewNote = () => {
    openEditorWithNote(createEmptyNote());
  };

  const openNote = (note: Note) => {
    openEditorWithNote(note);
  };

  const buildEditorSnapshot = (): Note => {
    const id = currentNote?.id ?? String(Date.now());
    const snapshot: Note = {
      id,
      title: title.trim() || 'Untitled Note',
      content: normalizeHtml(editorRef.current?.innerHTML ?? draftHtml),
      timestamp: currentNote?.timestamp ?? Date.now(),
      paperMode,
      alignMode,
      hasPageBorder,
      isPinned: currentNote?.isPinned ?? false,
      isDeleted: currentNote?.isDeleted ?? false,
    };

    return snapshot;
  };

  const hasUnsavedChanges = useMemo(() => {
    if (!currentNote) {
      return false;
    }

    return (
      (title.trim() || 'Untitled Note') !== (currentNote.title.trim() || 'Untitled Note') ||
      normalizeHtml(draftHtml) !== normalizeHtml(currentNote.content) ||
      paperMode !== currentNote.paperMode ||
      alignMode !== currentNote.alignMode ||
      hasPageBorder !== Boolean(currentNote.hasPageBorder)
    );
  }, [alignMode, currentNote, draftHtml, hasPageBorder, paperMode, title]);

  const cachePdfForNote = async (note: Note) => {
    const payload = createExportPayload(note);
    const blob = await createPdfBlob(payload);
    const dataUrl = await blobToDataUrl(blob);
    const cache = prunePdfCache();
    const now = Date.now();
    const expiresAt = now + PDF_CACHE_TTL;

    cache[note.id] = {
      noteId: note.id,
      noteTimestamp: note.timestamp,
      fileName: payload.fileName,
      dataUrl,
      createdAt: now,
      expiresAt,
    };

    writePdfCache(cache);

    return {
      blob,
      fileName: payload.fileName,
      fromCache: false,
      expiresAt,
    };
  };

  useEffect(() => {
    if (view !== 'edit' || !currentNote) {
      return;
    }

    if (!hasUnsavedChanges) {
      if (saveState === 'unsaved') {
        setSaveState('saved');
      }
      return;
    }

    setSaveState('unsaved');

    const timeoutId = setTimeout(() => {
      const noteSnapshot = buildEditorSnapshot();
      if (!noteSnapshot) {
        return;
      }

      setSaveState('saving');
      const updatedNote: Note = {
        ...noteSnapshot,
        timestamp: Date.now(),
      };

      setNotes((previousNotes) => {
        const exists = previousNotes.some((n) => n.id === updatedNote.id);
        const next = exists
          ? previousNotes.map((n) => (n.id === updatedNote.id ? updatedNote : n))
          : [updatedNote, ...previousNotes];
        return sortNotes(next);
      });

      setCurrentNote(updatedNote);
      void cachePdfForNote(updatedNote).catch(() => {});

      setSaveState('saved');
    }, 3000);

    return () => clearTimeout(timeoutId);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [title, draftHtml, paperMode, alignMode, hasPageBorder, hasUnsavedChanges, view, currentNote]);

  const getPdfForCurrentNote = async () => {
    const noteSnapshot = buildEditorSnapshot();

    if (!currentNote) {
      setCurrentNote(noteSnapshot);
    }

    const cache = prunePdfCache();
    const cached = cache[noteSnapshot.id];
    const canUseSavedCache = Boolean(cached && !hasUnsavedChanges && cached.noteTimestamp === currentNote?.timestamp);

    if (canUseSavedCache && cached) {
      try {
        return {
          blob: dataUrlToBlob(cached.dataUrl),
          fileName: cached.fileName,
          fromCache: true,
          expiresAt: cached.expiresAt,
        };
      } catch (cacheError) {
        console.warn('Failed to restore PDF from cache, generating fresh PDF:', cacheError);
      }
    }

    const payload = createExportPayload(noteSnapshot);
    const blob = await createPdfBlob(payload);
    const expiresAt = Date.now() + PDF_CACHE_TTL;

    if (!hasUnsavedChanges) {
      try {
        const dataUrl = await blobToDataUrl(blob);
        cache[noteSnapshot.id] = {
          noteId: noteSnapshot.id,
          noteTimestamp: currentNote?.timestamp ?? noteSnapshot.timestamp,
          fileName: payload.fileName,
          dataUrl,
          createdAt: Date.now(),
          expiresAt,
        };
        writePdfCache(cache);
      } catch (cacheError) {
        console.warn('Could not cache generated PDF data URL:', cacheError);
      }
    }

    return {
      blob,
      fileName: payload.fileName,
      fromCache: false,
      expiresAt,
    };
  };

  const saveNote = async () => {
    const noteSnapshot = buildEditorSnapshot();

    if (!noteSnapshot || isSaving) {
      return;
    }

    const updatedNote: Note = {
      ...noteSnapshot,
      timestamp: Date.now(),
    };

    setIsSaving(true);
    setSaveState('saving');
    setExportMessage('');

    setNotes((previousNotes) => {
      const exists = previousNotes.some((note) => note.id === updatedNote.id);
      const next = exists
        ? previousNotes.map((note) => (note.id === updatedNote.id ? updatedNote : note))
        : [updatedNote, ...previousNotes];
      return sortNotes(next);
    });

    try {
      await cachePdfForNote(updatedNote);
    } catch (error) {
      console.error('Failed to prepare PDF cache:', error);
    }

    setSaveState('saved');
    setIsSaving(false);
    navigateTo('list');
    resetEditorState();
  };

  const deleteNote = (id: string) => {
    setNotes((previousNotes) =>
      sortNotes(
        previousNotes.map((note) =>
          note.id === id ? { ...note, isDeleted: true, timestamp: Date.now() } : note
        )
      )
    );

    if (currentNote?.id === id) {
      navigateTo('list');
      resetEditorState();
    }
  };

  const togglePinNote = (id: string) => {
    setNotes((previousNotes) =>
      sortNotes(
        previousNotes.map((note) =>
          note.id === id ? { ...note, isPinned: !note.isPinned, timestamp: Date.now() } : note
        )
      )
    );
  };

  const restoreNote = (id: string) => {
    setNotes((previousNotes) =>
      sortNotes(
        previousNotes.map((note) => (note.id === id ? { ...note, isDeleted: false, timestamp: Date.now() } : note))
      )
    );
  };

  const permanentlyDeleteNote = (id: string) => {
    setNotes((previousNotes) => previousNotes.filter((note) => note.id !== id));

    const cache = prunePdfCache();

    if (cache[id]) {
      delete cache[id];
      writePdfCache(cache);
    }
  };

  const runEditorCommand = (command: string, value?: string) => {
    restoreSelection();
    execCommand(command, value);
    syncEditorState();
  };

  const applyFontSize = (size: string) => {
    setFontSizeValue(size);
    restoreSelection();

    const selection = window.getSelection();
    if (!selection || selection.rangeCount === 0 || !editorRef.current) {
      return;
    }

    const range = selection.getRangeAt(0);
    if (!editorRef.current.contains(range.commonAncestorContainer)) {
      return;
    }

    if (!range.collapsed) {
      execCommand('fontSize', '7');
      const fontElements = editorRef.current.querySelectorAll(
        "font[size='7'], span[style*='xxx-large'], span[style*='-webkit-xxx-large']"
      );
      let firstSpan: HTMLElement | null = null;
      let lastSpan: HTMLElement | null = null;

      fontElements.forEach((el) => {
        const span = document.createElement('span');
        span.style.fontSize = `${size}pt`;
        span.innerHTML = el.innerHTML;
        el.parentNode?.replaceChild(span, el);
        if (!firstSpan) firstSpan = span;
        lastSpan = span;
      });

      if (firstSpan && lastSpan) {
        const newRange = document.createRange();
        newRange.setStartBefore(firstSpan);
        newRange.setEndAfter(lastSpan);
        selection.removeAllRanges();
        selection.addRange(newRange);
        savedRangeRef.current = newRange.cloneRange();
      }
    } else {
      const span = document.createElement('span');
      span.style.fontSize = `${size}pt`;
      const zwsp = document.createTextNode('\u200B');
      span.appendChild(zwsp);
      range.insertNode(span);
      const newRange = document.createRange();
      newRange.setStart(zwsp, 1);
      newRange.collapse(true);
      selection.removeAllRanges();
      selection.addRange(newRange);
      savedRangeRef.current = newRange.cloneRange();
    }

    syncEditorState();
  };

  const applyListFormatting = (ordered: boolean) => {
    restoreSelection();

    const selection = window.getSelection();

    if (!selection || selection.rangeCount === 0 || !editorRef.current) {
      return;
    }

    const range = selection.getRangeAt(0);

    if (!editorRef.current.contains(range.commonAncestorContainer)) {
      return;
    }

    const selectedFragment = range.cloneContents();
    const fragmentContainer = document.createElement('div');
    fragmentContainer.appendChild(selectedFragment);

    const selectedLines = (fragmentContainer.innerText || selection.toString())
      .split(/\n+/)
      .map((item) => item.trim())
      .filter(Boolean);

    const listElement = document.createElement(ordered ? 'ol' : 'ul');

    (selectedLines.length > 0 ? selectedLines : ['List item']).forEach((item) => {
      const listItem = document.createElement('li');
      listItem.textContent = item;
      listElement.appendChild(listItem);
    });

    range.deleteContents();
    range.insertNode(listElement);
    placeCaretAtNodeEnd(listElement.lastElementChild ?? listElement);
    syncEditorState();
  };

  const handleOpenDateModal = () => {
    captureSelection();
    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');
    const hours = String(now.getHours()).padStart(2, '0');
    const minutes = String(now.getMinutes()).padStart(2, '0');

    setSelectedDateInput(`${year}-${month}-${day}`);
    setSelectedTimeInput(`${hours}:${minutes}`);
    setIsDateModalOpen(true);
  };

  const setPresetDate = (daysAgo: number) => {
    const d = new Date();
    d.setDate(d.getDate() - daysAgo);
    const year = d.getFullYear();
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    setSelectedDateInput(`${year}-${month}-${day}`);
  };

  const handleApplyDate = (overrideDate?: string) => {
    const targetDate = overrideDate ?? selectedDateInput;
    if (!targetDate) {
      setIsDateModalOpen(false);
      return;
    }

    const [year, month, day] = targetDate.split('-').map(Number);
    const [hours, minutes] = (includeTimeInStamp && selectedTimeInput ? selectedTimeInput : '12:00').split(':').map(Number);
    const chosenDateObj = new Date(year, (month || 1) - 1, day || 1, hours || 0, minutes || 0);

    const formatted = includeTimeInStamp
      ? chosenDateObj.toLocaleString('en-US', {
          month: 'short',
          day: 'numeric',
          year: 'numeric',
          hour: 'numeric',
          minute: '2-digit',
        })
      : chosenDateObj.toLocaleDateString('en-US', {
          month: 'short',
          day: 'numeric',
          year: 'numeric',
        });

    restoreSelection();
    const editor = editorRef.current;
    if (editor) {
      editor.focus();
      execCommand('insertText', `${formatted} `);
      syncEditorState();
    }

    if (updateNoteDateAlso && currentNote) {
      const newTimestamp = chosenDateObj.getTime();
      setCurrentNote((prev) => (prev ? { ...prev, timestamp: newTimestamp } : null));
      setNotes((prevNotes) =>
        sortNotes(
          prevNotes.map((n) => (n.id === currentNote.id ? { ...n, timestamp: newTimestamp } : n))
        )
      );
    }

    setIsDateModalOpen(false);
  };

  const insertCurrentDateTime = () => {
    const stamp = new Date().toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
    });

    restoreSelection();
    const editor = editorRef.current;
    if (editor) {
      editor.focus();
      execCommand('insertText', `${stamp} `);
      syncEditorState();
    }
  };

  const insertPresetDaysAgo = (daysAgo: number) => {
    const d = new Date();
    d.setDate(d.getDate() - daysAgo);
    const stamp = d.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
    });

    restoreSelection();
    const editor = editorRef.current;
    if (editor) {
      editor.focus();
      execCommand('insertText', `${stamp} `);
      syncEditorState();
    }
  };

  const insertDateTime = insertCurrentDateTime;

  const handleDateMouseEnter = () => {
    if (paperHoverTimeoutRef.current) {
      clearTimeout(paperHoverTimeoutRef.current);
      paperHoverTimeoutRef.current = null;
    }
    if (textColorHoverTimeoutRef.current) {
      clearTimeout(textColorHoverTimeoutRef.current);
      textColorHoverTimeoutRef.current = null;
    }
    if (highlightHoverTimeoutRef.current) {
      clearTimeout(highlightHoverTimeoutRef.current);
      highlightHoverTimeoutRef.current = null;
    }
    setIsPaperHoverOpen(false);
    setIsTextColorOpen(false);
    setIsHighlightColorOpen(false);

    if (dateHoverTimeoutRef.current) {
      clearTimeout(dateHoverTimeoutRef.current);
      dateHoverTimeoutRef.current = null;
    }
    setIsDateHoverOpen(true);
  };

  const handleDateMouseLeave = () => {
    if (dateHoverTimeoutRef.current) {
      clearTimeout(dateHoverTimeoutRef.current);
    }
    dateHoverTimeoutRef.current = window.setTimeout(() => {
      setIsDateHoverOpen(false);
      dateHoverTimeoutRef.current = null;
    }, 250);
  };

  const handlePaperMouseEnter = () => {
    if (dateHoverTimeoutRef.current) {
      clearTimeout(dateHoverTimeoutRef.current);
      dateHoverTimeoutRef.current = null;
    }
    if (textColorHoverTimeoutRef.current) {
      clearTimeout(textColorHoverTimeoutRef.current);
      textColorHoverTimeoutRef.current = null;
    }
    if (highlightHoverTimeoutRef.current) {
      clearTimeout(highlightHoverTimeoutRef.current);
      highlightHoverTimeoutRef.current = null;
    }
    setIsDateHoverOpen(false);
    setIsTextColorOpen(false);
    setIsHighlightColorOpen(false);

    if (paperHoverTimeoutRef.current) {
      clearTimeout(paperHoverTimeoutRef.current);
      paperHoverTimeoutRef.current = null;
    }
    setIsPaperHoverOpen(true);
  };

  const handlePaperMouseLeave = () => {
    if (paperHoverTimeoutRef.current) {
      clearTimeout(paperHoverTimeoutRef.current);
    }
    paperHoverTimeoutRef.current = window.setTimeout(() => {
      setIsPaperHoverOpen(false);
      paperHoverTimeoutRef.current = null;
    }, 250);
  };

  const handleTextColorMouseEnter = () => {
    if (dateHoverTimeoutRef.current) {
      clearTimeout(dateHoverTimeoutRef.current);
      dateHoverTimeoutRef.current = null;
    }
    if (paperHoverTimeoutRef.current) {
      clearTimeout(paperHoverTimeoutRef.current);
      paperHoverTimeoutRef.current = null;
    }
    if (highlightHoverTimeoutRef.current) {
      clearTimeout(highlightHoverTimeoutRef.current);
      highlightHoverTimeoutRef.current = null;
    }
    setIsDateHoverOpen(false);
    setIsPaperHoverOpen(false);
    setIsHighlightColorOpen(false);

    if (textColorHoverTimeoutRef.current) {
      clearTimeout(textColorHoverTimeoutRef.current);
      textColorHoverTimeoutRef.current = null;
    }
    setIsTextColorOpen(true);
  };

  const handleTextColorMouseLeave = () => {
    if (textColorHoverTimeoutRef.current) {
      clearTimeout(textColorHoverTimeoutRef.current);
    }
    textColorHoverTimeoutRef.current = window.setTimeout(() => {
      setIsTextColorOpen(false);
      textColorHoverTimeoutRef.current = null;
    }, 250);
  };

  const handleHighlightColorMouseEnter = () => {
    if (dateHoverTimeoutRef.current) {
      clearTimeout(dateHoverTimeoutRef.current);
      dateHoverTimeoutRef.current = null;
    }
    if (paperHoverTimeoutRef.current) {
      clearTimeout(paperHoverTimeoutRef.current);
      paperHoverTimeoutRef.current = null;
    }
    if (textColorHoverTimeoutRef.current) {
      clearTimeout(textColorHoverTimeoutRef.current);
      textColorHoverTimeoutRef.current = null;
    }
    setIsDateHoverOpen(false);
    setIsPaperHoverOpen(false);
    setIsTextColorOpen(false);

    if (highlightHoverTimeoutRef.current) {
      clearTimeout(highlightHoverTimeoutRef.current);
      highlightHoverTimeoutRef.current = null;
    }
    setIsHighlightColorOpen(true);
  };

  const handleHighlightColorMouseLeave = () => {
    if (highlightHoverTimeoutRef.current) {
      clearTimeout(highlightHoverTimeoutRef.current);
    }
    highlightHoverTimeoutRef.current = window.setTimeout(() => {
      setIsHighlightColorOpen(false);
      highlightHoverTimeoutRef.current = null;
    }, 250);
  };

  const handleOpenLinkModal = () => {
    captureSelection();
    const selection = window.getSelection();
    let selectedText = '';
    let existingUrl = '';

    if (selection && selection.rangeCount > 0) {
      selectedText = selection.toString().trim();
      let node: Node | null = selection.anchorNode;
      while (node && node !== editorRef.current) {
        if (node.nodeType === Node.ELEMENT_NODE && (node as HTMLElement).tagName === 'A') {
          existingUrl = (node as HTMLAnchorElement).getAttribute('href') || (node as HTMLAnchorElement).href || '';
          if (!selectedText) {
            selectedText = node.textContent?.trim() || '';
          }
          break;
        }
        node = node.parentNode;
      }
    }

    setLinkTextInput(selectedText);
    setLinkUrlInput(existingUrl);
    setIsLinkModalOpen(true);
  };

  const handleApplyLink = () => {
    restoreSelection();
    const cleanUrl = normalizeLinkUrl(linkUrlInput);
    if (!cleanUrl) {
      setIsLinkModalOpen(false);
      return;
    }

    const text = linkTextInput.trim() || cleanUrl;
    const editor = editorRef.current;
    if (!editor) return;

    editor.focus();

    const selection = window.getSelection();
    const hasSelection = selection && selection.rangeCount > 0 && !selection.isCollapsed;

    if (hasSelection && selection.toString().trim() === text) {
      execCommand('createLink', cleanUrl);
    } else {
      const a = document.createElement('a');
      a.href = cleanUrl;
      a.textContent = text;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      execCommand('insertHTML', `${a.outerHTML}&nbsp;`);
    }

    syncEditorState();
    setIsLinkModalOpen(false);
    setLinkUrlInput('');
    setLinkTextInput('');
  };

  const handleRemoveLink = () => {
    restoreSelection();
    execCommand('unlink');
    syncEditorState();
    setIsLinkModalOpen(false);
    setLinkUrlInput('');
    setLinkTextInput('');
  };

  const toggleVoiceRecognition = () => {
    if (isListening && recognitionRef.current) {
      recognitionRef.current.stop();
      return;
    }

    const SpeechRecognitionApi = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognitionApi) {
      alert('Voice recognition is not supported in this browser.');
      return;
    }

    const recognition = new SpeechRecognitionApi();
    recognition.continuous = true;
    recognition.interimResults = false;
    recognition.lang = 'en-US';
    recognitionRef.current = recognition;

    recognition.onresult = (event: SpeechRecognitionEvent) => {
      let transcript = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        if (event.results[i].isFinal) {
          transcript += event.results[i][0].transcript;
        }
      }
      if (!transcript) return;

      const isTitleActive = document.activeElement === titleInputRef.current;
      const isEditorActive =
        editorRef.current &&
        (document.activeElement === editorRef.current || editorRef.current.contains(document.activeElement));

      const target = isTitleActive
        ? 'title'
        : isEditorActive
        ? 'content'
        : lastVoiceTargetRef.current;

      if (target === 'title') {
        const input = titleInputRef.current;
        if (input) {
          const start = input.selectionStart ?? input.value.length;
          const end = input.selectionEnd ?? input.value.length;
          const currentVal = input.value;
          const needsSpace =
            start > 0 && !/\s$/.test(currentVal.substring(0, start)) && !/^\s/.test(transcript);
          const formattedTranscript = (needsSpace ? ' ' : '') + transcript.trim();
          const nextVal = currentVal.substring(0, start) + formattedTranscript + currentVal.substring(end);
          const cappedVal = nextVal.slice(0, 100);
          setTitle(cappedVal);
          setSaveState('unsaved');
          window.requestAnimationFrame(() => {
            const nextCursor = Math.min(start + formattedTranscript.length, 100);
            input.setSelectionRange(nextCursor, nextCursor);
            if (document.activeElement !== input) {
              input.focus();
            }
          });
        } else {
          setTitle((prev) => {
            const needsSpace = prev.length > 0 && !/\s$/.test(prev) && !/^\s/.test(transcript);
            return (prev + (needsSpace ? ' ' : '') + transcript.trim()).slice(0, 100);
          });
          setSaveState('unsaved');
        }
      } else {
        restoreSelection();
        execCommand('insertText', transcript);
        syncEditorState();
      }
    };

    recognition.onend = () => {
      setIsListening(false);
      recognitionRef.current = null;
    };

    recognition.onerror = (event: SpeechRecognitionErrorEvent) => {
      console.error('Speech recognition error:', event.error);
      setIsListening(false);
      recognitionRef.current = null;
    };

    recognition.start();
    setIsListening(true);
  };

  const handlePdfDownload = async () => {
    setIsExportBusy(true);
    setExportMessage('');

    try {
      const pdfFile = await getPdfForCurrentNote();
      triggerBlobDownload(pdfFile.blob, pdfFile.fileName);
      const minutesLeft = Math.max(1, Math.round((pdfFile.expiresAt - Date.now()) / 60000));
      setExportMessage(
        pdfFile.fromCache
          ? `Downloaded the saved PDF. Cached copy will auto-delete in about ${minutesLeft} min.`
          : 'Downloaded a fresh PDF from the current note.',
      );
    } catch (error) {
      console.error('Download failed:', error);
      const msg = error instanceof Error ? error.message : 'Could not download the PDF right now.';
      setExportMessage(msg || 'Could not download the PDF right now.');
    } finally {
      setIsExportBusy(false);
    }
  };

  const sidebarLinkClass =
    'flex items-center gap-3 rounded-2xl px-4 py-3 text-left text-sm font-semibold text-slate-700 transition-all hover:bg-sky-50 hover:text-sky-700';

  return (
    <div className="min-h-screen flex flex-col bg-[linear-gradient(180deg,#f3fbff_0%,#f7fbff_45%,#eef7ff_100%)] text-slate-900">
      <header className="sticky top-0 z-40 w-full border-b border-sky-100 bg-white/95 backdrop-blur-sm">
        <div className="mx-auto flex h-16 w-full max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setIsSidebarOpen(true)}
              className="flex h-11 w-11 items-center justify-center rounded-2xl border border-slate-200 bg-white text-slate-700 transition-all hover:border-sky-200 hover:bg-sky-50 active:scale-95"
              aria-label="Open menu"
            >
              <Menu size={20} />
            </button>

            <button
              onClick={() => navigateTo('home')}
              className="flex items-center gap-2.5 text-left transition-transform active:scale-95 group"
            >
              <SkyLogo size="md" />
              <h1 className="text-xl font-black tracking-tight text-slate-900 flex items-center">
                <span className="text-sky-500 group-hover:text-sky-600 transition-colors">Sky</span>
                <span className="text-slate-900">Notes</span>
              </h1>
            </button>
          </div>

          {view === 'edit' ? (
            <div className="flex items-center gap-2">
              <div className="mr-2 hidden items-center gap-1.5 sm:flex">
                {saveState === 'saved' && (
                  <>
                    <span className="h-2 w-2 rounded-full bg-emerald-500"></span>
                    <span className="text-xs font-medium text-emerald-600">Saved</span>
                  </>
                )}
                {saveState === 'saving' && (
                  <>
                    <span className="h-2 w-2 rounded-full bg-amber-500 animate-pulse"></span>
                    <span className="text-xs font-medium text-amber-600">Saving...</span>
                  </>
                )}
                {saveState === 'unsaved' && (
                  <>
                    <span className="h-2 w-2 rounded-full bg-slate-400"></span>
                    <span className="text-xs font-medium text-slate-500">Unsaved</span>
                  </>
                )}
              </div>
              <button
                onClick={() => {
                  setIsExportModalOpen(true);
                  setExportMessage('');
                }}
                className="inline-flex h-11 items-center gap-2 rounded-2xl border border-sky-200 bg-sky-50 px-3 text-sm font-semibold text-sky-700 transition-all hover:bg-sky-100 active:scale-95"
              >
                <Download size={16} />
                <span className="hidden sm:inline">Export</span>
              </button>
              <button
                onClick={() => navigateTo('list')}
                className="inline-flex h-11 items-center gap-2 rounded-2xl border border-slate-200 bg-white px-3 text-sm font-semibold text-slate-700 transition-all hover:bg-slate-50 active:scale-95"
              >
                <FileText size={16} />
                <span className="hidden sm:inline">My Notes</span>
              </button>
              <button
                onClick={() => void saveNote()}
                disabled={isSaving}
                className="inline-flex h-11 items-center gap-2 rounded-2xl bg-sky-500 px-4 text-sm font-semibold text-white shadow-sm shadow-sky-200 transition-all hover:bg-sky-600 disabled:cursor-wait disabled:opacity-70 active:scale-95"
              >
                {isSaving ? <Loader2 size={16} className="animate-spin" /> : <Save size={16} />}
                {isSaving ? 'Saving...' : 'Save'}
              </button>
            </div>
          ) : (
            <div className="rounded-full bg-sky-50 px-3 py-1.5 text-xs font-semibold uppercase tracking-[0.2em] text-sky-600">
              {notes.length} {notes.length === 1 ? 'Note' : 'Notes'}
            </div>
          )}
        </div>
      </header>

      {isSidebarOpen && (
        <div className="fixed inset-0 z-50 flex">
          <button
            className="absolute inset-0 bg-slate-900/25 backdrop-blur-sm"
            onClick={() => setIsSidebarOpen(false)}
            aria-label="Close menu"
          />

          <aside className="relative z-10 flex h-full w-[84vw] max-w-xs flex-col border-r border-sky-100 bg-white px-4 pb-5 pt-4 shadow-xl">
            <div className="flex items-center justify-between">
              <button
                onClick={() => {
                  navigateTo('home');
                  setIsSidebarOpen(false);
                }}
                className="flex items-center gap-2.5 text-left transition-transform active:scale-95 group"
              >
                <SkyLogo size="sm" />
                <h2 className="text-xl font-black tracking-tight text-slate-900 flex items-center">
                  <span className="text-sky-500 group-hover:text-sky-600 transition-colors">Sky</span>
                  <span className="text-slate-900">Notes</span>
                </h2>
              </button>
              <button
                onClick={() => setIsSidebarOpen(false)}
                className="flex h-10 w-10 items-center justify-center rounded-2xl border border-slate-200 text-slate-500 transition-all hover:bg-slate-50 active:scale-95"
                aria-label="Close menu"
              >
                <X size={18} />
              </button>
            </div>

              <div className="mt-6 flex flex-1 flex-col gap-2">
              <button
                onClick={() => navigateTo('home')}
                className={sidebarLinkClass}
              >
                <Home size={18} />
                Home
              </button>

              <button
                onClick={() => navigateTo('list')}
                className={sidebarLinkClass}
              >
                <FileText size={18} />
                All Notes
              </button>

              <button onClick={createNewNote} className={sidebarLinkClass}>
                <Plus size={18} />
                New Note
              </button>

              <button
                onClick={() => navigateTo('trash')}
                className={sidebarLinkClass}
              >
                <Trash size={18} />
                Trash
              </button>

              <div className="my-4 h-px bg-sky-100" />

              <button
                onClick={() => navigateTo('about')}
                className={sidebarLinkClass}
              >
                <FileText size={18} />
                About
              </button>

              <button
                onClick={() => navigateTo('privacy')}
                className={sidebarLinkClass}
              >
                <FileText size={18} />
                Privacy Policy
              </button>

              <button
                onClick={() => navigateTo('contact')}
                className={sidebarLinkClass}
              >
                <Mail size={18} />
                Contact Us
              </button>

              <div className="mt-auto rounded-[24px] border border-sky-100 bg-sky-50/70 p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.18em] text-sky-500">Quick Tip</p>
                <p className="mt-2 text-sm leading-6 text-slate-600">
                  Save a note once and SkyNote keeps a ready PDF copy for quick download for about 20 minutes.
                </p>
              </div>
            </div>
          </aside>
        </div>
      )}

      {isExportModalOpen && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-4">
          <button
            className="absolute inset-0 bg-slate-950/20 backdrop-blur-md"
            onClick={() => setIsExportModalOpen(false)}
            aria-label="Close export dialog"
          />

          <div className="relative z-10 w-full max-w-sm rounded-[28px] border border-sky-100 bg-white p-5 shadow-2xl">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.22em] text-sky-500">Export</p>
                <h2 className="mt-1 text-2xl font-black tracking-tight text-slate-900">Export note</h2>
              </div>
              <button
                onClick={() => setIsExportModalOpen(false)}
                className="flex h-10 w-10 items-center justify-center rounded-2xl border border-slate-200 text-slate-500 transition-all hover:bg-slate-50 active:scale-95"
                aria-label="Close export dialog"
              >
                <X size={18} />
              </button>
            </div>

            <p className="mt-3 text-sm leading-6 text-slate-500">
              Download the prepared PDF instantly after saving.
            </p>

            <div className="mt-5 grid grid-cols-1 gap-3">
              <button
                onClick={() => void handlePdfDownload()}
                disabled={isExportBusy}
                className="flex items-center justify-center gap-3 rounded-2xl bg-sky-500 px-4 py-4 text-base font-semibold text-white shadow-sm shadow-sky-200 transition-all hover:bg-sky-600 disabled:cursor-wait disabled:opacity-70 active:scale-[0.99]"
              >
                {isExportBusy ? (
                  <>
                    <Loader2 size={18} className="animate-spin" />
                    Preparing PDF...
                  </>
                ) : (
                  <>
                    <Download size={18} />
                    Download PDF
                  </>
                )}
              </button>
            </div>

            <div className="mt-4 rounded-2xl bg-slate-50 px-4 py-3 text-sm text-slate-500">
              Saved PDF copies auto-delete after about 20 minutes so storage stays light.
            </div>

            {exportMessage && <p className="mt-4 text-sm font-medium text-sky-700">{exportMessage}</p>}
          </div>
        </div>
      )}

      {isLinkModalOpen && (
        <div className="fixed inset-0 z-[70] flex items-center justify-center p-4">
          <button
            className="absolute inset-0 bg-slate-950/20 backdrop-blur-md"
            onClick={() => setIsLinkModalOpen(false)}
            aria-label="Close link dialog"
          />

          <div className="relative z-10 w-full max-w-sm rounded-[28px] border border-sky-100 bg-white p-5 shadow-2xl">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-sky-50 text-sky-600">
                  <Link2 size={20} />
                </div>
                <div>
                  <h3 className="text-xl font-black tracking-tight text-slate-900">Add Link</h3>
                  <p className="text-xs text-slate-500">Clickable in exported PDF</p>
                </div>
              </div>
              <button
                onClick={() => setIsLinkModalOpen(false)}
                className="flex h-10 w-10 items-center justify-center rounded-2xl border border-slate-200 text-slate-500 transition-all hover:bg-slate-50 active:scale-95"
                aria-label="Close link dialog"
              >
                <X size={18} />
              </button>
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleApplyLink();
              }}
              className="mt-4 space-y-3"
            >
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1">
                  Link URL
                </label>
                <input
                  type="text"
                  autoFocus
                  value={linkUrlInput}
                  onChange={(e) => setLinkUrlInput(e.target.value)}
                  placeholder="https://example.com"
                  className="w-full rounded-2xl border border-slate-200 px-3.5 py-2.5 text-sm outline-none transition-all focus:border-sky-500 focus:ring-2 focus:ring-sky-100"
                />
              </div>

              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1">
                  Text to Display
                </label>
                <input
                  type="text"
                  value={linkTextInput}
                  onChange={(e) => setLinkTextInput(e.target.value)}
                  placeholder="e.g. My Website"
                  className="w-full rounded-2xl border border-slate-200 px-3.5 py-2.5 text-sm outline-none transition-all focus:border-sky-500 focus:ring-2 focus:ring-sky-100"
                />
              </div>

              <div className="mt-5 flex items-center justify-between gap-2 pt-2">
                <button
                  type="button"
                  onClick={handleRemoveLink}
                  className="rounded-2xl border border-slate-200 px-3 py-2.5 text-xs font-semibold text-slate-600 transition-all hover:bg-slate-50 active:scale-95"
                  title="Remove link from selection"
                >
                  Unlink
                </button>

                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => setIsLinkModalOpen(false)}
                    className="rounded-2xl border border-slate-200 px-3.5 py-2.5 text-xs font-semibold text-slate-600 transition-all hover:bg-slate-50 active:scale-95"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={!linkUrlInput.trim()}
                    className="rounded-2xl bg-sky-500 px-4 py-2.5 text-xs font-semibold text-white shadow-sm shadow-sky-200 transition-all hover:bg-sky-600 disabled:opacity-50 active:scale-95"
                  >
                    Insert Link
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}

      {isDateModalOpen && (
        <div className="fixed inset-0 z-[70] flex items-center justify-center p-4">
          <button
            className="absolute inset-0 bg-slate-950/20 backdrop-blur-md"
            onClick={() => setIsDateModalOpen(false)}
            aria-label="Close date picker"
          />

          <div className="relative z-10 w-full max-w-sm rounded-[28px] border border-sky-100 bg-white p-5 shadow-2xl">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-sky-50 text-sky-600">
                  <CalendarDays size={20} />
                </div>
                <div>
                  <h3 className="text-xl font-black tracking-tight text-slate-900">Select Date</h3>
                  <p className="text-xs text-slate-500">Pick any past, present, or future date</p>
                </div>
              </div>
              <button
                onClick={() => setIsDateModalOpen(false)}
                className="flex h-10 w-10 items-center justify-center rounded-2xl border border-slate-200 text-slate-500 transition-all hover:bg-slate-50 active:scale-95"
                aria-label="Close date picker"
              >
                <X size={18} />
              </button>
            </div>

            {/* Quick Presets */}
            <div className="mt-4">
              <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                Quick Presets
              </label>
              <div className="flex flex-wrap gap-1.5">
                <button
                  type="button"
                  onClick={() => setPresetDate(0)}
                  className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 transition-all hover:border-sky-300 hover:bg-sky-50 hover:text-sky-700 active:scale-95"
                >
                  Today
                </button>
                <button
                  type="button"
                  onClick={() => setPresetDate(1)}
                  className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 transition-all hover:border-sky-300 hover:bg-sky-50 hover:text-sky-700 active:scale-95"
                >
                  Yesterday (Back date)
                </button>
                <button
                  type="button"
                  onClick={() => setPresetDate(7)}
                  className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 transition-all hover:border-sky-300 hover:bg-sky-50 hover:text-sky-700 active:scale-95"
                >
                  1 Week Ago
                </button>
              </div>
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleApplyDate();
              }}
              className="mt-4 space-y-3"
            >
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1">
                  Calendar Date
                </label>
                <input
                  type="date"
                  value={selectedDateInput}
                  onChange={(e) => setSelectedDateInput(e.target.value)}
                  className="w-full rounded-2xl border border-slate-200 px-3.5 py-2.5 text-sm font-medium outline-none transition-all focus:border-sky-500 focus:ring-2 focus:ring-sky-100 cursor-pointer"
                />
              </div>

              {includeTimeInStamp && (
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1">
                    Time
                  </label>
                  <input
                    type="time"
                    value={selectedTimeInput}
                    onChange={(e) => setSelectedTimeInput(e.target.value)}
                    className="w-full rounded-2xl border border-slate-200 px-3.5 py-2.5 text-sm font-medium outline-none transition-all focus:border-sky-500 focus:ring-2 focus:ring-sky-100 cursor-pointer"
                  />
                </div>
              )}

              <div className="space-y-2 pt-1">
                <label className="flex items-center gap-2 cursor-pointer text-xs text-slate-600">
                  <input
                    type="checkbox"
                    checked={includeTimeInStamp}
                    onChange={(e) => setIncludeTimeInStamp(e.target.checked)}
                    className="h-4 w-4 rounded text-sky-500 focus:ring-sky-400 cursor-pointer"
                  />
                  <span>Include time (e.g. 7:30 PM)</span>
                </label>

                <label className="flex items-center gap-2 cursor-pointer text-xs text-slate-600">
                  <input
                    type="checkbox"
                    checked={updateNoteDateAlso}
                    onChange={(e) => setUpdateNoteDateAlso(e.target.checked)}
                    className="h-4 w-4 rounded text-sky-500 focus:ring-sky-400 cursor-pointer"
                  />
                  <span>Also update note's saved date in My Notes</span>
                </label>
              </div>

              <div className="mt-5 flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setIsDateModalOpen(false)}
                  className="rounded-2xl border border-slate-200 px-4 py-2.5 text-xs font-semibold text-slate-600 transition-all hover:bg-slate-50 active:scale-95"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={!selectedDateInput}
                  className="rounded-2xl bg-sky-500 px-5 py-2.5 text-xs font-semibold text-white shadow-sm shadow-sky-200 transition-all hover:bg-sky-600 disabled:opacity-50 active:scale-95"
                >
                  Insert Date
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <main className="flex-1 mx-auto w-full max-w-6xl px-3 pb-16 pt-4 sm:px-6 sm:pt-6">
        {view === 'home' && (
          <div className="space-y-4">
            <section className="overflow-hidden rounded-[28px] border border-sky-100 bg-white shadow-sm">
              <div className="bg-gradient-to-br from-sky-50 via-white to-sky-50 px-5 py-8 text-center sm:px-10 sm:py-12">
                <div className="mx-auto mb-3.5 flex justify-center">
                  <SkyLogo size="lg" />
                </div>
                <p className="text-xs font-semibold uppercase tracking-[0.28em] text-sky-500">Lightweight note-taking</p>
                <h2 className="mt-3 text-4xl font-black tracking-tight text-slate-900 sm:text-5xl">Write fast. Save clean.</h2>
                <p className="mx-auto mt-4 max-w-lg text-base leading-7 text-slate-500">
                  <span className="font-bold text-slate-800"><span className="text-sky-500">Sky</span>Notes</span> is a distraction-free notepad built for mobile browsers. No sign-ups, no cloud sync, no heavy installs — just open and write.
                </p>
                <div className="mt-7 flex flex-wrap items-center justify-center gap-3">
                  <button
                    onClick={createNewNote}
                    className="inline-flex items-center gap-2 rounded-full bg-sky-500 px-8 py-3.5 text-base font-semibold text-white shadow-lg shadow-sky-200 transition-all hover:bg-sky-600 active:scale-95"
                  >
                    <Plus size={20} />
                    Start writing
                  </button>
                  {notes.filter((n) => !n.isDeleted).length > 0 && (
                    <button
                      onClick={() => navigateTo('list')}
                      className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-6 py-3.5 text-base font-semibold text-slate-700 transition-all hover:bg-slate-50 active:scale-95"
                    >
                      <FileText size={18} />
                      My Notes ({notes.filter((n) => !n.isDeleted).length})
                    </button>
                  )}
                </div>
              </div>

              <div className="border-t border-sky-100 bg-white px-5 py-6 sm:px-10 sm:py-8">
                <p className="text-xs font-semibold uppercase tracking-[0.24em] text-sky-500">How it works</p>
                <h3 className="mt-2 text-2xl font-black tracking-tight text-slate-900">Three simple steps</h3>
                <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <div className="rounded-2xl bg-sky-50/60 p-4">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-500 text-white">
                      <Pen size={18} />
                    </div>
                    <h4 className="mt-3 text-sm font-bold text-slate-900">1. Create &amp; write</h4>
                    <p className="mt-1 text-sm leading-6 text-slate-500">Tap the button, name your note, and start typing — or use voice input to dictate hands-free.</p>
                  </div>
                  <div className="rounded-2xl bg-sky-50/60 p-4">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-500 text-white">
                      <Sparkles size={18} />
                    </div>
                    <h4 className="mt-3 text-sm font-bold text-slate-900">2. Format &amp; style</h4>
                    <p className="mt-1 text-sm leading-6 text-slate-500">Bold, italic, colors, alignment, lists, ruled paper — the toolbar gives you full control.</p>
                  </div>
                  <div className="rounded-2xl bg-sky-50/60 p-4">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-500 text-white">
                      <Download size={18} />
                    </div>
                    <h4 className="mt-3 text-sm font-bold text-slate-900">3. Save &amp; export</h4>
                    <p className="mt-1 text-sm leading-6 text-slate-500">Hit save and a PDF is generated instantly. Download it any time within the 20-minute cache window.</p>
                  </div>
                </div>
              </div>

              <div className="border-t border-sky-100 bg-slate-50/50 px-5 py-6 sm:px-10 sm:py-8">
                <p className="text-xs font-semibold uppercase tracking-[0.24em] text-sky-500">Features</p>
                <h3 className="mt-2 text-2xl font-black tracking-tight text-slate-900">Everything you need, nothing you don't</h3>
                <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {[
                    { icon: <Mic size={16} />, label: 'Voice to text', desc: 'Dictate notes hands-free using built-in speech recognition.' },
                    { icon: <Type size={16} />, label: 'Rich text editing', desc: 'Bold, italic, underline, font sizes, text and highlight colors.' },
                    { icon: <FileText size={16} />, label: 'Ruled paper mode', desc: 'Switch between clean white and lined notebook paper.' },
                    { icon: <Download size={16} />, label: 'Instant PDF export', desc: 'One-tap PDF generation cached for quick re-downloads.' },
                    { icon: <Pin size={16} />, label: 'Pin important notes', desc: 'Keep your most-used notes pinned at the top of the list.' },
                    { icon: <Zap size={16} />, label: 'Smart word suggestions', desc: 'Inline autocomplete powered by a 20K word dictionary.' },
                  ].map((feature) => (
                    <div key={feature.label} className="flex items-start gap-3 rounded-2xl bg-white p-3 ring-1 ring-sky-100">
                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-sky-50 text-sky-600">{feature.icon}</div>
                      <div>
                        <p className="text-sm font-bold text-slate-900">{feature.label}</p>
                        <p className="mt-0.5 text-sm leading-5 text-slate-500">{feature.desc}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="border-t border-sky-100 bg-white px-5 py-6 sm:px-10 sm:py-8">
                <p className="text-xs font-semibold uppercase tracking-[0.24em] text-sky-500">Why SkyNote</p>
                <h3 className="mt-2 text-2xl font-black tracking-tight text-slate-900">What makes it different</h3>
                <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <div className="rounded-2xl bg-emerald-50/60 p-4">
                    <Shield size={20} className="text-emerald-600" />
                    <h4 className="mt-3 text-sm font-bold text-slate-900">100 % private</h4>
                    <p className="mt-1 text-sm leading-6 text-slate-500">Notes live only in your browser storage. No accounts, no servers reading your data.</p>
                  </div>
                  <div className="rounded-2xl bg-amber-50/60 p-4">
                    <Smartphone size={20} className="text-amber-600" />
                    <h4 className="mt-3 text-sm font-bold text-slate-900">Mobile first</h4>
                    <p className="mt-1 text-sm leading-6 text-slate-500">Designed for Android and mobile browsers — no app install needed, works offline once loaded.</p>
                  </div>
                  <div className="rounded-2xl bg-violet-50/60 p-4">
                    <Zap size={20} className="text-violet-600" />
                    <h4 className="mt-3 text-sm font-bold text-slate-900">Zero friction</h4>
                    <p className="mt-1 text-sm leading-6 text-slate-500">No loading screens, no sign-up walls. Open the page and your notes are right there, instantly.</p>
                  </div>
                </div>
              </div>
            </section>

            <AdSenseSlot slot="top-banner" format="horizontal" label="Banner Ad" />
          </div>
        )}

        {view === 'list' && (
          <div className="space-y-4">
            <section className="rounded-[28px] border border-sky-100 bg-white px-5 py-4 shadow-sm">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.24em] text-sky-500">Your notes</p>
                  <h2 className="mt-1 text-2xl font-black tracking-tight text-slate-900">
                    {notes.filter((n) => !n.isDeleted).length} {notes.filter((n) => !n.isDeleted).length === 1 ? 'Note' : 'Notes'}
                  </h2>
                </div>
                <button
                  onClick={createNewNote}
                  className="inline-flex items-center gap-2 rounded-full bg-sky-500 px-5 py-2.5 text-sm font-semibold text-white shadow-sm shadow-sky-200 transition-all hover:bg-sky-600 active:scale-95"
                >
                  <Plus size={16} />
                  New Note
                </button>
              </div>
            </section>

            <AdSenseSlot slot="top-banner" format="horizontal" label="Banner Ad" />

            <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {notes.filter((note) => !note.isDeleted).length === 0 ? (
                <div className="col-span-full flex min-h-[48vh] flex-col items-center justify-center rounded-[28px] border border-sky-100 bg-white px-6 py-10 text-center shadow-sm">
                  <div className="flex h-20 w-20 items-center justify-center rounded-full bg-sky-50 text-sky-500">
                    <FileText size={40} />
                  </div>
                  <h3 className="mt-6 text-2xl font-black tracking-tight text-slate-900">No notes yet</h3>
                  <p className="mt-3 max-w-sm text-sm leading-6 text-slate-500">
                    Your notes will appear here. Create your first note to get started.
                  </p>
                  <button
                    onClick={createNewNote}
                    className="mt-8 inline-flex items-center gap-2 rounded-full bg-sky-500 px-8 py-3.5 text-base font-semibold text-white shadow-md shadow-sky-200 transition-all hover:bg-sky-600 active:scale-95"
                  >
                    <Plus size={20} />
                    Create Note
                  </button>
                </div>
              ) : (
                notes
                  .filter((note) => !note.isDeleted)
                  .map((note) => (
                    <article
                      key={note.id}
                      onClick={() => openNote(note)}
                      className={`group relative cursor-pointer rounded-[26px] border ${
                        note.isPinned ? 'border-amber-300 bg-amber-50/50' : 'border-sky-100 bg-white'
                      } p-5 shadow-sm transition-all hover:shadow-md active:scale-[0.985]`}
                    >
                      <div className="mb-3 flex items-start justify-between gap-3">
                        <div>
                          <div className="flex items-center gap-2">
                            {note.isPinned && <Pin size={16} className="text-amber-600" />}
                            <h3 className="line-clamp-1 text-lg font-black tracking-tight text-slate-900">
                              {note.title || 'Untitled Note'}
                            </h3>
                          </div>
                          <p className="mt-1 text-xs font-medium uppercase tracking-[0.18em] text-sky-500">
                            {note.paperMode === 'ruled' ? 'Ruled page' : note.paperMode === 'a4' ? 'A4 Page' : 'White page'}
                          </p>
                        </div>
                        <div className="flex gap-1">
                          <button
                            onClick={(event) => {
                              event.stopPropagation();
                              togglePinNote(note.id);
                            }}
                            className={`-m-1.5 rounded-xl p-1.5 transition-colors ${
                              note.isPinned
                                ? 'bg-amber-100 text-amber-600 hover:bg-amber-200'
                                : 'text-slate-300 hover:bg-amber-50 hover:text-amber-500'
                            }`}
                            aria-label={note.isPinned ? 'Unpin note' : 'Pin note'}
                          >
                            <Pin size={18} />
                          </button>
                          <button
                            onClick={(event) => {
                              event.stopPropagation();
                              deleteNote(note.id);
                            }}
                            className="-m-1.5 rounded-xl p-1.5 text-slate-300 transition-colors hover:bg-red-50 hover:text-red-500"
                            aria-label="Delete note"
                          >
                            <Trash2 size={18} />
                          </button>
                        </div>
                      </div>

                      <p className="min-h-[4.75rem] line-clamp-3 text-sm leading-6 text-slate-600">{htmlToText(note.content) || 'No content'}</p>

                      <div className="mt-4 flex items-center gap-1.5 border-t border-slate-100 pt-4 text-xs font-medium text-slate-400">
                        <Clock size={14} />
                        {formatTimestamp(note.timestamp)}
                      </div>
                    </article>
                  ))
              )}
            </section>
          </div>
        )}

        {view === 'edit' && (
          <>
            <section className="overflow-hidden rounded-[30px] border border-sky-100 bg-white shadow-sm">
            <div className="border-b border-sky-100 px-4 py-4 sm:px-6">
              <div className="flex items-center gap-3">
                <input
                  ref={titleInputRef}
                  type="text"
                  value={title}
                  onChange={(event) => {
                    setTitle(event.target.value);
                    window.requestAnimationFrame(updateInlineSuggestion);
                  }}
                  onFocus={() => {
                    lastVoiceTargetRef.current = 'title';
                    window.requestAnimationFrame(updateInlineSuggestion);
                  }}
                  onSelect={() => {
                    lastVoiceTargetRef.current = 'title';
                    window.requestAnimationFrame(updateInlineSuggestion);
                  }}
                  onKeyUp={() => {
                    window.requestAnimationFrame(updateInlineSuggestion);
                  }}
                  onKeyDown={(event) => {
                    if (event.key === 'Tab' && inlineSuggestionSuffix) {
                      event.preventDefault();
                      acceptInlineSuggestion();
                    }
                  }}
                  onBlur={() => {
                    setTimeout(() => {
                      if (
                        document.activeElement !== titleInputRef.current &&
                        !editorRef.current?.contains(document.activeElement)
                      ) {
                        clearInlineSuggestion();
                      }
                    }, 150);
                  }}
                  placeholder="Name your note"
                  className="min-w-0 flex-1 bg-transparent text-3xl font-black tracking-tight text-slate-900 outline-none placeholder:text-slate-300"
                  maxLength={100}
                />
                <button
                  type="button"
                  onMouseDown={(event) => event.preventDefault()}
                  onClick={toggleVoiceRecognition}
                  className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border transition-all active:scale-95 ${
                    isListening
                      ? 'border-red-300 bg-red-50 text-red-500 shadow-sm shadow-red-100'
                      : 'border-slate-200 bg-white text-slate-500 hover:border-sky-200 hover:bg-sky-50 hover:text-sky-600'
                  }`}
                  aria-label={isListening ? 'Stop voice input' : 'Start voice input'}
                  title={isListening ? 'Stop voice input' : 'Start voice input'}
                >
                  {isListening ? (
                    <span className="relative flex h-5 w-5 items-center justify-center">
                      <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-red-400 opacity-75" />
                      <span className="relative inline-flex h-3 w-3 rounded-full bg-red-500" />
                    </span>
                  ) : (
                    <Mic size={20} />
                  )}
                </button>
              </div>
              {isListening && (
                <p className="mt-2 text-sm font-medium text-red-500 animate-pulse">Listening… speak now</p>
              )}
              {!isListening && (
                <p className="mt-2 text-sm text-slate-500">
                  White paper is default. Ruled paper keeps the writing aligned with notebook-style lines.
                </p>
              )}
            </div>

            <div className="border-b border-sky-100 bg-slate-50/90 p-2.5 sm:px-4">
              <div className="flex flex-wrap items-center gap-1.5 sm:gap-2">
                <div className="skynote-tool-group">
                  <button
                    type="button"
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => runEditorCommand('undo')}
                    className="skynote-tool-btn"
                    title="Undo (Ctrl+Z)"
                    aria-label="Undo"
                  >
                    <Undo2 size={15} />
                  </button>
                  <div className="skynote-divider" />
                  <button
                    type="button"
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => runEditorCommand('redo')}
                    className="skynote-tool-btn"
                    title="Redo (Ctrl+Y)"
                    aria-label="Redo"
                  >
                    <Redo2 size={15} />
                  </button>
                </div>

                <div className="skynote-tool-group">
                  <button
                    type="button"
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => runEditorCommand('bold')}
                    className="skynote-tool-btn font-bold"
                    title="Bold (Ctrl+B)"
                    aria-label="Bold"
                  >
                    <Bold size={15} />
                  </button>
                  <div className="skynote-divider" />
                  <button
                    type="button"
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => runEditorCommand('italic')}
                    className="skynote-tool-btn italic"
                    title="Italic (Ctrl+I)"
                    aria-label="Italic"
                  >
                    <Italic size={15} />
                  </button>
                  <div className="skynote-divider" />
                  <button
                    type="button"
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => runEditorCommand('underline')}
                    className="skynote-tool-btn underline"
                    title="Underline (Ctrl+U)"
                    aria-label="Underline"
                  >
                    <Underline size={15} />
                  </button>
                </div>

                <div className="skynote-tool-group px-2">
                  <Type size={14} className="mr-1 text-slate-400 shrink-0" />
                  <select
                    value={fontSizeValue}
                    onChange={(event) => applyFontSize(event.target.value)}
                    className="h-8 bg-transparent text-xs font-semibold text-slate-700 outline-none cursor-pointer pr-1"
                    aria-label="Font size"
                    title="Font Size (Word scale)"
                  >
                    {FONT_SIZES.map((size) => (
                      <option key={size.value} value={size.value}>
                        {size.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="skynote-tool-group">
                  {/* Text Color Dropdown */}
                  <div
                    ref={textColorGroupRef}
                    className="relative flex items-center"
                    onMouseEnter={handleTextColorMouseEnter}
                    onMouseLeave={handleTextColorMouseLeave}
                  >
                    <button
                      type="button"
                      onMouseDown={(e) => e.preventDefault()}
                      onClick={(e) => {
                        e.stopPropagation();
                        if (textColorHoverTimeoutRef.current) {
                          clearTimeout(textColorHoverTimeoutRef.current);
                          textColorHoverTimeoutRef.current = null;
                        }
                        if (dateHoverTimeoutRef.current) {
                          clearTimeout(dateHoverTimeoutRef.current);
                          dateHoverTimeoutRef.current = null;
                        }
                        if (paperHoverTimeoutRef.current) {
                          clearTimeout(paperHoverTimeoutRef.current);
                          paperHoverTimeoutRef.current = null;
                        }
                        if (highlightHoverTimeoutRef.current) {
                          clearTimeout(highlightHoverTimeoutRef.current);
                          highlightHoverTimeoutRef.current = null;
                        }
                        setIsDateHoverOpen(false);
                        setIsPaperHoverOpen(false);
                        setIsHighlightColorOpen(false);
                        setIsTextColorOpen(true);
                      }}
                      className={`skynote-tool-btn flex-col gap-0.5 px-2 h-8 justify-center ${
                        isTextColorOpen ? 'active' : ''
                      }`}
                      title="Text Color (Hover to choose color)"
                      aria-label="Text color"
                    >
                      <div className="flex items-center gap-0.5">
                        <span className="text-xs font-black text-slate-800 leading-none">A</span>
                        <ChevronDown
                          size={10}
                          className={`text-slate-400 transition-transform duration-150 ${
                            isTextColorOpen ? 'rotate-180 text-sky-600' : ''
                          }`}
                        />
                      </div>
                      <span
                        className="h-1 w-3.5 rounded-full border border-black/10"
                        style={{ backgroundColor: textColor }}
                      />
                    </button>

                    {isTextColorOpen && (
                      <div
                        className="absolute left-0 top-full z-50 pt-1.5 w-56 before:absolute before:-top-2.5 before:left-0 before:w-12 before:h-2.5 before:content-['']"
                        onMouseEnter={handleTextColorMouseEnter}
                        onMouseLeave={handleTextColorMouseLeave}
                        onClick={(e) => e.stopPropagation()}
                      >
                        <div className="rounded-xl border border-sky-100 bg-white p-2 shadow-xl backdrop-blur-md">
                          <div className="flex items-center justify-between px-1 pb-1.5 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                            <span>Text Color</span>
                            <span
                              className="h-3 w-3 rounded-full border border-slate-300 shadow-xs"
                              style={{ backgroundColor: textColor }}
                            />
                          </div>

                          <div className="grid grid-cols-6 gap-1 p-0.5">
                            {TEXT_PALETTE.map((color) => {
                              const isActive = textColor.toLowerCase() === color.value.toLowerCase();
                              const isDark = [
                                '#0f172a',
                                '#334155',
                                '#2563eb',
                                '#4f46e5',
                                '#9333ea',
                                '#15803d',
                                '#b91c1c',
                                '#e11d48',
                              ].includes(color.value.toLowerCase());
                              return (
                                <button
                                  key={color.value}
                                  type="button"
                                  onMouseDown={(e) => e.preventDefault()}
                                  onMouseEnter={() => {
                                    setTextColor(color.value);
                                    runEditorCommand('foreColor', color.value);
                                  }}
                                  onClick={() => {
                                    setTextColor(color.value);
                                    runEditorCommand('foreColor', color.value);
                                    setIsTextColorOpen(false);
                                  }}
                                  className={`h-6 w-6 rounded-lg border border-slate-200 shadow-xs flex items-center justify-center transition-all hover:scale-110 active:scale-95 ${
                                    isActive ? 'ring-2 ring-sky-500 ring-offset-1 z-10' : ''
                                  }`}
                                  style={{ backgroundColor: color.value }}
                                  title={color.name}
                                  aria-label={color.name}
                                >
                                  {isActive && (
                                    <Check size={12} className={isDark ? 'text-white' : 'text-slate-800'} />
                                  )}
                                </button>
                              );
                            })}
                          </div>

                          <div className="my-1.5 h-px bg-slate-100" />

                          <div className="flex items-center justify-between gap-1.5">
                            <label
                              onMouseDown={(e) => e.preventDefault()}
                              className="relative flex flex-1 items-center justify-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-sky-50 hover:text-sky-700 hover:border-sky-200 transition-colors cursor-pointer"
                              title="Pick custom hex color"
                            >
                              <Palette size={12} className="text-sky-600 shrink-0" />
                              <span>Custom...</span>
                              <input
                                type="color"
                                value={textColor}
                                onChange={(e) => {
                                  setTextColor(e.target.value);
                                  runEditorCommand('foreColor', e.target.value);
                                }}
                                className="sr-only"
                              />
                            </label>
                            <button
                              type="button"
                              onMouseDown={(e) => e.preventDefault()}
                              onMouseEnter={() => {
                                setTextColor('#0f172a');
                                runEditorCommand('foreColor', '#0f172a');
                              }}
                              onClick={() => {
                                setTextColor('#0f172a');
                                runEditorCommand('foreColor', '#0f172a');
                                setIsTextColorOpen(false);
                              }}
                              className="rounded-lg px-2 py-1 text-[11px] font-semibold text-slate-500 hover:bg-slate-100 hover:text-slate-800 transition-colors"
                              title="Reset to default text color"
                            >
                              Reset
                            </button>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>

                  <div className="skynote-divider" />

                  {/* Highlight Color Dropdown */}
                  <div
                    ref={highlightGroupRef}
                    className="relative flex items-center"
                    onMouseEnter={handleHighlightColorMouseEnter}
                    onMouseLeave={handleHighlightColorMouseLeave}
                  >
                    <button
                      type="button"
                      onMouseDown={(e) => e.preventDefault()}
                      onClick={(e) => {
                        e.stopPropagation();
                        if (highlightHoverTimeoutRef.current) {
                          clearTimeout(highlightHoverTimeoutRef.current);
                          highlightHoverTimeoutRef.current = null;
                        }
                        if (dateHoverTimeoutRef.current) {
                          clearTimeout(dateHoverTimeoutRef.current);
                          dateHoverTimeoutRef.current = null;
                        }
                        if (paperHoverTimeoutRef.current) {
                          clearTimeout(paperHoverTimeoutRef.current);
                          paperHoverTimeoutRef.current = null;
                        }
                        if (textColorHoverTimeoutRef.current) {
                          clearTimeout(textColorHoverTimeoutRef.current);
                          textColorHoverTimeoutRef.current = null;
                        }
                        setIsDateHoverOpen(false);
                        setIsPaperHoverOpen(false);
                        setIsTextColorOpen(false);
                        setIsHighlightColorOpen(true);
                      }}
                      className={`skynote-tool-btn flex-col gap-0.5 px-2 h-8 justify-center ${
                        isHighlightColorOpen ? 'active' : ''
                      }`}
                      title="Highlight Color (Hover to choose color)"
                      aria-label="Highlight color"
                    >
                      <div className="flex items-center gap-0.5">
                        <Highlighter size={13} className="text-slate-700 leading-none" />
                        <ChevronDown
                          size={10}
                          className={`text-slate-400 transition-transform duration-150 ${
                            isHighlightColorOpen ? 'rotate-180 text-sky-600' : ''
                          }`}
                        />
                      </div>
                      <span
                        className="h-1 w-3.5 rounded-full border border-black/10"
                        style={{
                          backgroundColor:
                            highlightColor === 'transparent' ? '#cbd5e1' : highlightColor,
                        }}
                      />
                    </button>

                    {isHighlightColorOpen && (
                      <div
                        className="absolute left-0 top-full z-50 pt-1.5 w-56 before:absolute before:-top-2.5 before:left-0 before:w-12 before:h-2.5 before:content-['']"
                        onMouseEnter={handleHighlightColorMouseEnter}
                        onMouseLeave={handleHighlightColorMouseLeave}
                        onClick={(e) => e.stopPropagation()}
                      >
                        <div className="rounded-xl border border-sky-100 bg-white p-2 shadow-xl backdrop-blur-md">
                          <div className="flex items-center justify-between px-1 pb-1.5 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                            <span>Highlight</span>
                            <span
                              className="h-3 w-3 rounded-full border border-slate-300 shadow-xs"
                              style={{
                                backgroundColor:
                                  highlightColor === 'transparent' ? '#cbd5e1' : highlightColor,
                              }}
                            />
                          </div>

                          <button
                            type="button"
                            onMouseDown={(e) => e.preventDefault()}
                            onMouseEnter={() => {
                              setHighlightColor('transparent');
                              runEditorCommand('hiliteColor', 'transparent');
                            }}
                            onClick={() => {
                              setHighlightColor('transparent');
                              runEditorCommand('hiliteColor', 'transparent');
                              setIsHighlightColorOpen(false);
                            }}
                            className="flex w-full items-center justify-between rounded-lg px-2 py-1 text-left text-[11px] font-semibold text-slate-700 hover:bg-rose-50 hover:text-rose-700 transition-colors mb-1"
                          >
                            <span className="flex items-center gap-1.5">
                              <span className="flex h-3.5 w-3.5 items-center justify-center rounded-full border border-slate-300 bg-white">
                                <span className="h-px w-2 bg-rose-500 rotate-45" />
                              </span>
                              No Highlight
                            </span>
                            <span className="text-[10px] text-slate-400">Clear</span>
                          </button>

                          <div className="grid grid-cols-6 gap-1 p-0.5">
                            {HIGHLIGHT_PALETTE.map((color) => {
                              const isActive =
                                highlightColor.toLowerCase() === color.value.toLowerCase();
                              return (
                                <button
                                  key={color.value}
                                  type="button"
                                  onMouseDown={(e) => e.preventDefault()}
                                  onMouseEnter={() => {
                                    setHighlightColor(color.value);
                                    runEditorCommand('hiliteColor', color.value);
                                  }}
                                  onClick={() => {
                                    setHighlightColor(color.value);
                                    runEditorCommand('hiliteColor', color.value);
                                    setIsHighlightColorOpen(false);
                                  }}
                                  className={`h-6 w-6 rounded-lg border border-slate-200 shadow-xs flex items-center justify-center transition-all hover:scale-110 active:scale-95 ${
                                    isActive ? 'ring-2 ring-sky-500 ring-offset-1 z-10' : ''
                                  }`}
                                  style={{ backgroundColor: color.value }}
                                  title={color.name}
                                  aria-label={color.name}
                                >
                                  {isActive && <Check size={12} className="text-slate-800" />}
                                </button>
                              );
                            })}
                          </div>

                          <div className="my-1.5 h-px bg-slate-100" />

                          <label
                            onMouseDown={(e) => e.preventDefault()}
                            className="relative flex w-full items-center justify-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-sky-50 hover:text-sky-700 hover:border-sky-200 transition-colors cursor-pointer"
                            title="Pick custom highlight color"
                          >
                            <Palette size={12} className="text-sky-600 shrink-0" />
                            <span>Custom Highlight...</span>
                            <input
                              type="color"
                              value={highlightColor === 'transparent' ? '#fef08a' : highlightColor}
                              onChange={(e) => {
                                setHighlightColor(e.target.value);
                                runEditorCommand('hiliteColor', e.target.value);
                              }}
                              className="sr-only"
                            />
                          </label>
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                <div className="skynote-tool-group">
                  <button
                    type="button"
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => setAlignMode('left')}
                    className={`skynote-tool-btn ${alignMode === 'left' ? 'active' : ''}`}
                    title="Align Left"
                    aria-label="Left align note"
                  >
                    <AlignLeft size={15} />
                  </button>
                  <button
                    type="button"
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => setAlignMode('center')}
                    className={`skynote-tool-btn ${alignMode === 'center' ? 'active' : ''}`}
                    title="Align Center"
                    aria-label="Center align note"
                  >
                    <AlignCenter size={15} />
                  </button>
                  <button
                    type="button"
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => setAlignMode('right')}
                    className={`skynote-tool-btn ${alignMode === 'right' ? 'active' : ''}`}
                    title="Align Right"
                    aria-label="Right align note"
                  >
                    <AlignRight size={15} />
                  </button>
                  <button
                    type="button"
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => setAlignMode('justify')}
                    className={`skynote-tool-btn ${alignMode === 'justify' ? 'active' : ''}`}
                    title="Justify"
                    aria-label="Justify note"
                  >
                    <AlignJustify size={15} />
                  </button>
                </div>

                <div className="skynote-tool-group">
                  <button
                    type="button"
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => applyListFormatting(false)}
                    className="skynote-tool-btn"
                    title="Bullet List"
                    aria-label="Bullet list"
                  >
                    <List size={15} />
                  </button>
                  <div className="skynote-divider" />
                  <button
                    type="button"
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => applyListFormatting(true)}
                    className="skynote-tool-btn"
                    title="Numbered List"
                    aria-label="Numbered list"
                  >
                    <ListOrdered size={15} />
                  </button>
                </div>

                <div className="skynote-tool-group">
                  <button
                    type="button"
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={handleOpenLinkModal}
                    className="skynote-tool-btn gap-1 px-2.5"
                    title="Insert Hyperlink (Ctrl+K)"
                    aria-label="Insert Link"
                  >
                    <Link2 size={14} className="text-sky-500" />
                    <span className="text-xs font-semibold">Link</span>
                  </button>
                  <div className="skynote-divider" />
                  <div
                    ref={dateGroupRef}
                    className="relative flex items-center"
                    onMouseEnter={handleDateMouseEnter}
                    onMouseLeave={handleDateMouseLeave}
                  >
                    <button
                      type="button"
                      onMouseDown={(event) => event.preventDefault()}
                      onClick={(e) => {
                        e.stopPropagation();
                        if (dateHoverTimeoutRef.current) {
                          clearTimeout(dateHoverTimeoutRef.current);
                          dateHoverTimeoutRef.current = null;
                        }
                        if (paperHoverTimeoutRef.current) {
                          clearTimeout(paperHoverTimeoutRef.current);
                          paperHoverTimeoutRef.current = null;
                        }
                        if (textColorHoverTimeoutRef.current) {
                          clearTimeout(textColorHoverTimeoutRef.current);
                          textColorHoverTimeoutRef.current = null;
                        }
                        if (highlightHoverTimeoutRef.current) {
                          clearTimeout(highlightHoverTimeoutRef.current);
                          highlightHoverTimeoutRef.current = null;
                        }
                        setIsPaperHoverOpen(false);
                        setIsTextColorOpen(false);
                        setIsHighlightColorOpen(false);
                        setIsDateHoverOpen(true);
                      }}
                      className={`skynote-tool-btn gap-1.5 px-2.5 ${isDateHoverOpen ? 'active' : ''}`}
                      title="Insert Date (Hover for calendar & options)"
                      aria-label="Insert Date"
                    >
                      <CalendarDays size={14} className="text-sky-500" />
                      <span className="text-xs font-semibold">Date</span>
                      <ChevronDown
                        size={12}
                        className={`text-slate-400 transition-transform duration-150 ${
                          isDateHoverOpen ? 'rotate-180 text-sky-600' : ''
                        }`}
                      />
                    </button>

                    {isDateHoverOpen && (
                      <div
                        className="absolute left-0 top-full z-50 pt-1.5 w-52 before:absolute before:-top-2.5 before:left-0 before:w-20 before:h-2.5 before:content-['']"
                        onMouseEnter={handleDateMouseEnter}
                        onMouseLeave={handleDateMouseLeave}
                      >
                        <div className="rounded-xl border border-sky-100 bg-white p-1.5 shadow-xl backdrop-blur-md">
                          <div className="px-2 py-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                            Date & Time
                          </div>

                          <div className="space-y-0.5">
                            {/* Today / Current */}
                            <button
                              type="button"
                              onMouseDown={(event) => event.preventDefault()}
                              onClick={() => {
                                setIsDateHoverOpen(false);
                                insertCurrentDateTime();
                              }}
                              className="flex w-full items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-left text-xs font-semibold text-slate-700 hover:bg-sky-50 hover:text-sky-700 transition-colors"
                            >
                              <Clock size={14} className="text-sky-500 shrink-0" />
                              <span>Today (Now)</span>
                            </button>

                            {/* Yesterday / Back date */}
                            <button
                              type="button"
                              onMouseDown={(event) => event.preventDefault()}
                              onClick={() => {
                                setIsDateHoverOpen(false);
                                insertPresetDaysAgo(1);
                              }}
                              className="flex w-full items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-left text-xs font-semibold text-slate-700 hover:bg-amber-50 hover:text-amber-800 transition-colors"
                            >
                              <CalendarDays size={14} className="text-amber-500 shrink-0" />
                              <span>Yesterday</span>
                            </button>
                          </div>

                          <div className="my-1 h-px bg-slate-100" />

                          {/* Calendar Picker Modal */}
                          <button
                            type="button"
                            onMouseDown={(event) => event.preventDefault()}
                            onClick={() => {
                              setIsDateHoverOpen(false);
                              handleOpenDateModal();
                            }}
                            className="flex w-full items-center gap-2.5 rounded-lg bg-sky-50/80 px-2.5 py-1.5 text-left text-xs font-bold text-sky-700 hover:bg-sky-100 transition-colors"
                          >
                            <CalendarDays size={14} className="text-sky-600 shrink-0" />
                            <span>Pick from Calendar...</span>
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                <div className="skynote-tool-group ml-auto sm:ml-0">
                  <div
                    ref={paperGroupRef}
                    className="relative flex items-center"
                    onMouseEnter={handlePaperMouseEnter}
                    onMouseLeave={handlePaperMouseLeave}
                  >
                    <button
                      type="button"
                      onMouseDown={(event) => event.preventDefault()}
                      onClick={(e) => {
                        e.stopPropagation();
                        if (paperHoverTimeoutRef.current) {
                          clearTimeout(paperHoverTimeoutRef.current);
                          paperHoverTimeoutRef.current = null;
                        }
                        if (dateHoverTimeoutRef.current) {
                          clearTimeout(dateHoverTimeoutRef.current);
                          dateHoverTimeoutRef.current = null;
                        }
                        if (textColorHoverTimeoutRef.current) {
                          clearTimeout(textColorHoverTimeoutRef.current);
                          textColorHoverTimeoutRef.current = null;
                        }
                        if (highlightHoverTimeoutRef.current) {
                          clearTimeout(highlightHoverTimeoutRef.current);
                          highlightHoverTimeoutRef.current = null;
                        }
                        setIsDateHoverOpen(false);
                        setIsTextColorOpen(false);
                        setIsHighlightColorOpen(false);
                        setIsPaperHoverOpen(true);
                      }}
                      className={`skynote-tool-btn gap-1.5 px-2.5 ${isPaperHoverOpen ? 'active' : ''}`}
                      title="Select paper layout (White, Ruled, A4 Page)"
                      aria-label="Select paper layout"
                    >
                      <FileText size={14} className="text-sky-500" />
                      <span className="text-xs font-semibold">
                        {paperMode === 'plain' ? 'White' : paperMode === 'ruled' ? 'Ruled' : 'A4 Page'}
                      </span>
                      {hasPageBorder && (
                        <span
                          className="h-1.5 w-1.5 rounded-full bg-sky-500 shrink-0"
                          title="4-Side Page Border is ON"
                        />
                      )}
                      <ChevronDown
                        size={12}
                        className={`text-slate-400 transition-transform duration-150 ${
                          isPaperHoverOpen ? 'rotate-180 text-sky-600' : ''
                        }`}
                      />
                    </button>

                    {isPaperHoverOpen && (
                      <div
                        className="absolute right-0 sm:left-0 sm:right-auto top-full z-50 pt-1.5 w-52 before:absolute before:-top-2.5 before:right-0 sm:before:left-0 sm:before:right-auto before:w-24 before:h-2.5 before:content-['']"
                        onMouseEnter={handlePaperMouseEnter}
                        onMouseLeave={handlePaperMouseLeave}
                      >
                        <div className="rounded-xl border border-sky-100 bg-white p-1.5 shadow-xl backdrop-blur-md">
                          <div className="px-2 py-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                            Paper Layout
                          </div>

                          <div className="space-y-0.5">
                            {PAPER_OPTIONS.map((option) => {
                              const isActive = paperMode === option.value;
                              return (
                                <button
                                  key={option.value}
                                  type="button"
                                  onMouseDown={(event) => event.preventDefault()}
                                  onClick={() => {
                                    setPaperMode(option.value);
                                    setIsPaperHoverOpen(false);
                                  }}
                                  className={`flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs transition-colors ${
                                    isActive
                                      ? 'bg-sky-50 font-bold text-sky-700'
                                      : 'font-medium text-slate-700 hover:bg-slate-50 hover:text-slate-900'
                                  }`}
                                >
                                  <div className="flex items-center gap-2.5">
                                    {option.value === 'ruled' ? (
                                      <AlignJustify size={14} className="text-amber-500 shrink-0" />
                                    ) : option.value === 'a4' ? (
                                      <Square size={13} className="text-sky-600 shrink-0" />
                                    ) : (
                                      <FileText size={14} className="text-sky-500 shrink-0" />
                                    )}
                                    <span>{option.label}</span>
                                  </div>
                                  {isActive && <Check size={14} className="text-sky-600 shrink-0" />}
                                </button>
                              );
                            })}
                          </div>

                          <div className="my-1 h-px bg-slate-100" />

                          <button
                            type="button"
                            onMouseDown={(event) => event.preventDefault()}
                            onClick={() => setHasPageBorder((prev) => !prev)}
                            className="flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs font-medium text-slate-700 hover:bg-sky-50 hover:text-sky-700 transition-colors"
                          >
                            <span className="flex items-center gap-2.5">
                              <Square size={13} className={hasPageBorder ? 'text-sky-600' : 'text-slate-400'} />
                              <span>4-Side Border</span>
                            </span>
                            <span
                              className={`rounded px-1.5 py-0.5 text-[9px] font-bold transition-colors ${
                                hasPageBorder ? 'bg-sky-600 text-white' : 'bg-slate-100 text-slate-500'
                              }`}
                            >
                              {hasPageBorder ? 'ON' : 'OFF'}
                            </span>
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>

            <div
              ref={editorCanvasRef}
              className={`relative transition-colors ${
                paperMode === 'a4'
                  ? 'skynote-a4-canvas p-3 py-6 sm:p-8 sm:py-10'
                  : 'bg-sky-50/40 p-3 sm:p-6'
              }`}
            >
              {paperMode === 'a4' && (
                <div className="mx-auto mb-4 flex max-w-[794px] items-center justify-between rounded-2xl border border-slate-200/80 bg-white px-4 py-2.5 shadow-sm">
                  <div className="flex items-center gap-2 text-xs font-bold text-slate-700">
                    <span className="h-2.5 w-2.5 rounded-full bg-sky-500 shadow-xs"></span>
                    <span>A4 Page (210 × 297 mm)</span>
                  </div>
                  <div className="flex items-center gap-2 text-xs">
                    <span className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-semibold text-slate-600">
                      1" Margins
                    </span>
                    <button
                      type="button"
                      onClick={() => setHasPageBorder((prev) => !prev)}
                      className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[11px] font-bold transition-all ${
                        hasPageBorder
                          ? 'border-sky-500 bg-sky-500 text-white shadow-xs'
                          : 'border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
                      }`}
                      title="Toggle Page Border"
                    >
                      <span>Border: {hasPageBorder ? 'ON' : 'OFF'}</span>
                    </button>
                  </div>
                </div>
              )}

              {inlineSuggestionSuffix && suggestionCoords && (
                <button
                  type="button"
                  onPointerDown={(event) => {
                    event.preventDefault();
                    acceptInlineSuggestion();
                  }}
                  onMouseDown={(event) => event.preventDefault()}
                  onTouchStart={(event) => {
                    event.preventDefault();
                    acceptInlineSuggestion();
                  }}
                  onClick={acceptInlineSuggestion}
                  className="skynote-suggestion-hint"
                  style={{
                    top: `${suggestionCoords.y}px`,
                    left: `${suggestionCoords.x}px`,
                  }}
                  aria-label="Use word suggestion"
                  title="Press Tab to complete word"
                >
                  <span className="skynote-suggestion-text">
                    <span className="text-slate-500 font-medium">{suggestionPrefixRef.current}</span>
                    <span className="text-sky-600 font-bold">{inlineSuggestionSuffix}</span>
                  </span>
                  <span className="skynote-suggestion-key">Tab ⇥</span>
                </button>
              )}

              <div
                ref={editorRef}
                contentEditable
                suppressContentEditableWarning
                data-placeholder="Start writing here. Use the toolbar for rich text, lists, colors, alignment, and date."
                className={`note-editor min-h-[56vh] rounded-[24px] px-4 py-5 text-[17px] text-slate-800 outline-none ${getAlignClass(
                  alignMode,
                )} ${getPaperEditorClass(paperMode)} ${hasPageBorder ? 'has-page-border' : ''}`}
                onFocus={() => {
                  captureSelection();
                  lastVoiceTargetRef.current = 'content';
                  window.requestAnimationFrame(updateInlineSuggestion);
                }}
                onInput={() => {
                  isEditorTypingRef.current = true;
                  lastVoiceTargetRef.current = 'content';
                  syncEditorState();
                  window.requestAnimationFrame(updateInlineSuggestion);
                }}
                onKeyDown={(event) => {
                  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
                    event.preventDefault();
                    handleOpenLinkModal();
                    return;
                  }

                  if (event.key === 'Tab' && inlineSuggestionSuffix) {
                    event.preventDefault();
                    acceptInlineSuggestion();
                  }
                }}
                onKeyUp={() => {
                  lastVoiceTargetRef.current = 'content';
                  captureSelection();
                  window.requestAnimationFrame(updateInlineSuggestion);
                }}
                onMouseUp={() => {
                  lastVoiceTargetRef.current = 'content';
                  captureSelection();
                  window.requestAnimationFrame(updateInlineSuggestion);
                }}
                onTouchEnd={() => {
                  lastVoiceTargetRef.current = 'content';
                  captureSelection();
                  window.requestAnimationFrame(updateInlineSuggestion);
                }}
                onBlur={() => {
                  isEditorTypingRef.current = false;
                  captureSelection();
                  setTimeout(() => {
                    if (
                      document.activeElement !== titleInputRef.current &&
                      !editorRef.current?.contains(document.activeElement)
                    ) {
                      clearInlineSuggestion();
                    }
                  }, 150);
                }}
              />
            </div>

              <div className="flex items-center justify-between border-t border-sky-100 px-4 py-3 text-xs font-medium text-slate-500 sm:px-6">
                <span>{currentPlainText.length} characters</span>
                <span>
                  {paperMode === 'ruled'
                    ? 'Ruled page'
                    : paperMode === 'a4'
                    ? 'A4 Page (1" margins)'
                    : 'Plain white page'}
                </span>
              </div>
            </section>

            <section className="mt-4 overflow-hidden rounded-[30px] border border-sky-100 bg-white p-4 shadow-sm sm:p-5">
              <div className="mb-3 flex items-center justify-between gap-2 text-[11px] font-semibold uppercase tracking-[0.2em] text-sky-500">
                <span>Ads</span>
                <span className="rounded-full bg-sky-50 px-2 py-1 text-[10px] text-slate-500">Sponsored</span>
              </div>
              <div className="overflow-hidden rounded-[24px] border border-sky-100 bg-sky-50/40 p-3 sm:p-4">
                <InlineAd
                  client={INLINE_EDITOR_AD_CLIENT}
                  slot={INLINE_EDITOR_AD_SLOT}
                  className="min-h-[90px] w-full overflow-hidden rounded-2xl bg-white px-2 py-3"
                />
              </div>
            </section>
          </>
        )}

        {view === 'about' && (
          <div className="mx-auto w-full max-w-3xl">
            <section className="rounded-[30px] border border-sky-100 bg-white p-6 shadow-sm sm:p-8">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-sky-50 text-sky-500">
                <FileText size={28} />
              </div>
              <p className="mt-6 text-xs font-semibold uppercase tracking-[0.24em] text-sky-500">About</p>
              <h2 className="mt-2 text-3xl font-black tracking-tight text-slate-900">About SkyNotes</h2>
              <div className="mt-6 space-y-5 text-[15px] leading-8 text-slate-600">
                <p>
                  SkyNotes is a fast and lightweight online notes application designed to help people write, organize, and share ideas effortlessly. It provides a clean writing environment where users can focus on their thoughts without unnecessary distractions or complex tools.
                </p>
                <p>
                  With SkyNotes, users can quickly create notes, format text, export documents, and share their work whenever needed. The platform is built to be simple, reliable, and accessible from anywhere with an internet connection.
                </p>
                <p>
                  Our goal is to create practical digital tools that are easy to use, efficient, and helpful in everyday work, learning, and creativity.
                </p>
                <p>
                  SkyNotes is developed and maintained by <strong>Neuraon Technologies</strong>, a technology company focused on building modern software products and web tools for users around the world. Through the Neuraon platform, we aim to develop high-quality digital solutions that prioritize simplicity, performance, and real-world usefulness.
                </p>
                <p>
                  We continuously improve SkyNotes by refining its features, improving performance, and listening to user feedback. Our mission is to build reliable technology that empowers people to write, think, and create more effectively.
                </p>
              </div>
            </section>
          </div>
        )}

        {view === 'privacy' && (
          <div className="mx-auto w-full max-w-3xl">
            <section className="rounded-[30px] border border-sky-100 bg-white p-6 shadow-sm sm:p-8">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-sky-50 text-sky-500">
                <FileText size={28} />
              </div>
              <p className="mt-6 text-xs font-semibold uppercase tracking-[0.24em] text-sky-500">Privacy</p>
              <h2 className="mt-2 text-3xl font-black tracking-tight text-slate-900">Privacy Policy</h2>
              <p className="mt-3 text-sm font-medium text-slate-500">Last updated: March 2026</p>

              <div className="mt-8 space-y-8 text-[15px] leading-8 text-slate-600">
                <section>
                  <p>
                    SkyNotes (&quot;we&quot;, &quot;our&quot;, or &quot;us&quot;) operates the SkyNotes website. This page explains how we
                    collect, use, and protect your information when you use our service.
                  </p>
                </section>

                <section>
                  <h3 className="text-lg font-bold tracking-tight text-slate-900">Information We Do Not Collect</h3>
                  <p className="mt-2">
                    SkyNotes is designed to work without requiring users to create an account. We do not ask
                    for personal information such as your name, email address, or phone number.
                  </p>
                </section>

                <section>
                  <h3 className="text-lg font-bold tracking-tight text-slate-900">Notes and Content</h3>
                  <p className="mt-2">
                    Notes created in the editor are processed within your browser. We do not store personal
                    notes on our servers unless required for technical functionality.
                  </p>
                </section>

                <section>
                  <h3 className="text-lg font-bold tracking-tight text-slate-900">Cookies and Advertising</h3>
                  <p className="mt-2">
                    SkyNotes uses third-party advertising services such as Google AdSense to display
                    advertisements.
                  </p>
                  <p className="mt-2">
                    Google and its partners may use cookies to show ads based on your visits to this website
                    and other websites on the internet. These cookies allow Google to display relevant
                    advertisements to users.
                  </p>
                  <p className="mt-2">
                    Users may opt out of personalized advertising by visiting the Google Ads Settings page.
                  </p>
                </section>

                <section>
                  <h3 className="text-lg font-bold tracking-tight text-slate-900">Third-Party Services</h3>
                  <p className="mt-2">
                    We may use third-party services for analytics, hosting, and advertising. These services
                    may collect certain information automatically, including:
                  </p>
                  <ul className="mt-3 list-disc space-y-1 pl-6 text-slate-600">
                    <li>IP address</li>
                    <li>Browser type</li>
                    <li>Device information</li>
                    <li>Pages visited</li>
                  </ul>
                  <p className="mt-3">
                    This information is used only for improving the website and providing advertisements.
                  </p>
                </section>

                <section>
                  <h3 className="text-lg font-bold tracking-tight text-slate-900">Children&apos;s Information</h3>
                  <p className="mt-2">
                    SkyNotes does not knowingly collect personal information from children under the age of
                    13.
                  </p>
                </section>

                <section>
                  <h3 className="text-lg font-bold tracking-tight text-slate-900">Changes to This Privacy Policy</h3>
                  <p className="mt-2">
                    We may update this Privacy Policy from time to time. Any changes will be posted on this
                    page with an updated revision date.
                  </p>
                </section>

                <section>
                  <h3 className="text-lg font-bold tracking-tight text-slate-900">Contact</h3>
                  <p className="mt-2">
                    If you have any questions about this Privacy Policy, please contact us through the
                    official website.
                  </p>
                  <p className="mt-2">
                    SkyNotes is part of the Neuraon platform and is developed with the goal of creating
                    useful software for users worldwide.
                  </p>
                </section>
              </div>
            </section>
          </div>
        )}

        {view === 'contact' && (
          <div className="mx-auto w-full max-w-lg">
            <section className="rounded-[30px] border border-sky-100 bg-white p-6 shadow-sm sm:p-8">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-sky-50 text-sky-500">
                <Mail size={28} />
              </div>
              <p className="mt-6 text-xs font-semibold uppercase tracking-[0.24em] text-sky-500">Contact</p>
              <h2 className="mt-2 text-3xl font-black tracking-tight text-slate-900">Contact Us</h2>
              <p className="mt-3 text-sm leading-7 text-slate-500">
                Send feedback, feature ideas, or support questions. SkyNotes stays light, fast, and easy to use.
              </p>
              <form
                className="mt-8 space-y-5"
                onSubmit={async (event) => {
                  event.preventDefault();
                  if (!contactName.trim() || !contactEmail.trim() || !contactMessage.trim()) {
                    setContactStatus({ type: 'error', text: 'Please fill in your name, email, and message.' });
                    return;
                  }

                  setIsContactSending(true);
                  setContactStatus(null);

                  try {
                    const response = await fetch('https://formsubmit.co/ajax/neuraon.ds@gmail.com', {
                      method: 'POST',
                      headers: {
                        'Content-Type': 'application/json',
                        Accept: 'application/json',
                      },
                      body: JSON.stringify({
                        name: contactName.trim(),
                        email: contactEmail.trim(),
                        message: contactMessage.trim(),
                        _subject: 'SkyNotes Contact Request',
                        _template: 'table',
                        _captcha: 'false',
                        _autoresponse:
                          'Thanks for contacting SkyNotes. We received your message and will review it soon.',
                      }),
                    });

                    const result = (await response.json().catch(() => null)) as { message?: string } | null;

                    if (!response.ok) {
                      throw new Error(result?.message || 'Message could not be sent right now.');
                    }

                    setContactStatus({
                      type: 'success',
                      text: 'Message sent successfully. It has been delivered to our inbox.',
                    });
                    setContactName('');
                    setContactEmail('');
                    setContactMessage('');
                  } catch (error) {
                    setContactStatus({
                      type: 'error',
                      text:
                        error instanceof Error
                          ? error.message
                          : 'Message could not be sent right now. Please try again in a moment.',
                    });
                  } finally {
                    setIsContactSending(false);
                  }
                }}
              >
                <div>
                  <label className="mb-2 block text-sm font-semibold text-slate-700">Your Name</label>
                  <input
                    type="text"
                    required
                    value={contactName}
                    onChange={(event) => setContactName(event.target.value)}
                    className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3.5 text-slate-700 outline-none transition-all focus:border-sky-300 focus:bg-white focus:ring-4 focus:ring-sky-100"
                    placeholder="John Doe"
                  />
                </div>
                <div>
                  <label className="mb-2 block text-sm font-semibold text-slate-700">Email Address</label>
                  <input
                    type="email"
                    required
                    value={contactEmail}
                    onChange={(event) => setContactEmail(event.target.value)}
                    className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3.5 text-slate-700 outline-none transition-all focus:border-sky-300 focus:bg-white focus:ring-4 focus:ring-sky-100"
                    placeholder="john@example.com"
                  />
                </div>
                <div>
                  <label className="mb-2 block text-sm font-semibold text-slate-700">Message</label>
                  <textarea
                    required
                    rows={5}
                    value={contactMessage}
                    onChange={(event) => setContactMessage(event.target.value)}
                    className="w-full resize-none rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3.5 text-slate-700 outline-none transition-all focus:border-sky-300 focus:bg-white focus:ring-4 focus:ring-sky-100"
                    placeholder="Tell us what you would like to improve."
                  />
                </div>
                {contactStatus && (
                  <div
                    className={`rounded-2xl px-4 py-3 text-sm font-medium ${
                      contactStatus.type === 'success'
                        ? 'border border-emerald-200 bg-emerald-50 text-emerald-700'
                        : 'border border-red-200 bg-red-50 text-red-700'
                    }`}
                  >
                    {contactStatus.text}
                  </div>
                )}
                <button
                  type="submit"
                  disabled={isContactSending}
                  className="flex w-full items-center justify-center gap-2 rounded-2xl bg-sky-500 py-4 text-base font-semibold text-white shadow-md shadow-sky-200 transition-all hover:bg-sky-600 active:scale-[0.99] disabled:cursor-not-allowed disabled:bg-sky-300"
                >
                  {isContactSending ? (
                    <>
                      <Loader2 size={18} className="animate-spin" />
                      Sending...
                    </>
                  ) : (
                    'Send Message'
                  )}
                </button>
              </form>
            </section>
          </div>
        )}

        {view === 'trash' && (
          <div className="space-y-4">
            <section className="rounded-[28px] border border-sky-100 bg-white px-5 py-5 shadow-sm">
              <p className="text-xs font-semibold uppercase tracking-[0.24em] text-sky-500">Trash</p>
              <div className="mt-2 flex items-end justify-between gap-4">
                <div>
                  <h2 className="text-3xl font-black tracking-tight text-slate-900">Deleted notes</h2>
                  <p className="mt-2 max-w-xl text-sm leading-6 text-slate-500">
                    Notes in trash can be restored. They will be permanently deleted after 30 days.
                  </p>
                </div>
              </div>
            </section>

            <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {notes.filter((note) => note.isDeleted).length === 0 ? (
                <div className="col-span-full flex min-h-[48vh] flex-col items-center justify-center rounded-[28px] border border-sky-100 bg-white px-6 py-10 text-center shadow-sm">
                  <div className="flex h-20 w-20 items-center justify-center rounded-full bg-sky-50 text-sky-500">
                    <Trash size={40} />
                  </div>
                  <h3 className="mt-6 text-2xl font-black tracking-tight text-slate-900">No deleted notes</h3>
                  <p className="mt-3 max-w-sm text-sm leading-6 text-slate-500">
                    Deleted notes will appear here and can be recovered within 30 days.
                  </p>
                  <button
                    onClick={() => navigateTo('list')}
                    className="mt-8 inline-flex items-center gap-2 rounded-full bg-sky-500 px-8 py-3.5 text-base font-semibold text-white shadow-md shadow-sky-200 transition-all hover:bg-sky-600 active:scale-95"
                  >
                    <RotateCcw size={20} />
                    Back to Notes
                  </button>
                </div>
              ) : (
                notes
                  .filter((note) => note.isDeleted)
                  .sort((a, b) => b.timestamp - a.timestamp)
                  .map((note) => (
                    <article
                      key={note.id}
                      className="relative rounded-[26px] border border-red-100 bg-red-50/50 p-5 shadow-sm transition-all"
                    >
                      <div className="mb-3 flex items-start justify-between gap-3">
                        <div>
                          <h3 className="line-clamp-1 text-lg font-black tracking-tight text-slate-900">
                            {note.title || 'Untitled Note'}
                          </h3>
                          <p className="mt-1 text-xs font-medium uppercase tracking-[0.18em] text-red-500">
                            {note.paperMode === 'ruled' ? 'Ruled page' : note.paperMode === 'a4' ? 'A4 Page' : 'White page'}
                          </p>
                        </div>
                      </div>

                      <p className="min-h-[4.75rem] line-clamp-3 text-sm leading-6 text-slate-600">{htmlToText(note.content) || 'No content'}</p>

                      <div className="mt-4 flex items-center justify-between gap-2 border-t border-red-200 pt-4">
                        <div className="flex items-center gap-1.5 text-xs font-medium text-slate-400">
                          <Clock size={14} />
                          {formatTimestamp(note.timestamp)}
                        </div>
                        <div className="flex gap-2">
                          <button
                            onClick={() => restoreNote(note.id)}
                            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-500 px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-emerald-600"
                            aria-label="Restore note"
                          >
                            <RotateCcw size={14} />
                            Restore
                          </button>
                          <button
                            onClick={() => permanentlyDeleteNote(note.id)}
                            className="inline-flex items-center gap-1.5 rounded-xl bg-red-500 px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-red-600"
                            aria-label="Permanently delete note"
                          >
                            <Trash size={14} />
                            Delete
                          </button>
                        </div>
                      </div>
                    </article>
                  ))
              )}
            </section>
          </div>
        )}
      </main>

      {view === 'list' && (
        <button
          onClick={createNewNote}
          className="skynote-floating-action fixed right-4 z-20 flex h-14 w-14 items-center justify-center rounded-[22px] bg-sky-500 text-white shadow-lg shadow-sky-200 transition-all hover:bg-sky-600 active:scale-90 sm:right-5 sm:h-16 sm:w-16 sm:rounded-[24px]"
          aria-label="Create note"
        >
          <Plus size={30} />
        </button>
      )}

      {view !== 'edit' && (
        <footer className="mt-auto w-full border-t border-sky-100 bg-white/90 py-6 backdrop-blur-sm">
          <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-4 text-xs text-slate-500 sm:flex-row">
            <div className="flex items-center gap-2.5 text-center sm:text-left">
              <SkyLogo size="sm" />
              <span className="font-bold text-slate-800">
                <span className="text-sky-500">Sky</span>Notes
              </span>
              <span className="text-slate-300">•</span>
              <span className="text-slate-500">
                © {new Date().getFullYear()} Neuraon Technologies
              </span>
            </div>
            <div className="flex flex-wrap items-center justify-center gap-4 text-xs font-medium text-slate-600 sm:gap-5">
              <button
                onClick={() => navigateTo('about')}
                className="transition-colors hover:text-sky-600 hover:underline"
              >
                About
              </button>
              <span className="text-slate-300">•</span>
              <button
                onClick={() => navigateTo('privacy')}
                className="transition-colors hover:text-sky-600 hover:underline"
              >
                Privacy Policy
              </button>
              <span className="text-slate-300">•</span>
              <button
                onClick={() => navigateTo('contact')}
                className="transition-colors hover:text-sky-600 hover:underline"
              >
                Contact
              </button>
            </div>
          </div>
        </footer>
      )}
    </div>
  );
}