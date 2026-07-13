import { useEffect, useState, useRef } from 'react'
import { Mic, MicOff } from 'lucide-react'

// Same SpeechRecognition types
declare global {
  interface Window {
    SpeechRecognition: any;
    webkitSpeechRecognition: any;
  }
}

export default function WidgetPage() {
  return null
}
