const inrFormatter = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

export function formatPaiseToINR(paise: number): string {
  if (!Number.isSafeInteger(paise)) {
    throw new RangeError('Paise amount must be a safe integer')
  }
  return inrFormatter.format(paise / 100)
}
