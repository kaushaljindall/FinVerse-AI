import React, { useState, useEffect } from 'react'
import { motion } from 'framer-motion'

export function TypingEffect({ text, speed = 15 }) {
  const [displayed, setDisplayed] = useState('')

  useEffect(() => {
    let index = 0
    setDisplayed('') // reset

    if (!text) return

    const interval = setInterval(() => {
      setDisplayed((prev) => prev + text.charAt(index))
      index++
      if (index >= text.length) {
        clearInterval(interval)
      }
    }, speed)

    return () => clearInterval(interval)
  }, [text, speed])

  return (
    <span>
      {displayed}
      {displayed.length < (text?.length || 0) && (
        <motion.span
          animate={{ opacity: [1, 0, 1] }}
          transition={{ duration: 0.6, repeat: Infinity }}
          style={{ display: 'inline-block', width: '6px', height: '12px', background: 'currentColor', marginLeft: '2px', verticalAlign: 'middle' }}
        />
      )}
    </span>
  )
}
