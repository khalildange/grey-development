module.exports = {
  content: ['./index.html', './developments/**/*.html', './about/*.html', './invest/*.html', './src/*.html', './privacy/*.html', './404.html'],
  theme: {
    extend: {
      // Role names follow the tokens in :root (index.html), so they change with .on-void.
      colors: {
        porcelain:'var(--fg)', body:'var(--fg-2)', muted:'var(--fg-3)',
        line:'var(--line)', panel:'var(--card)', error:'var(--error)',
        gold:'rgb(var(--gold-rgb) / <alpha-value>)', 'gold-ink':'var(--accent-text)',
        ink:'#F4F1EA', void:'#111211', offwhite:'#F5F3EE',
      },
      fontFamily: { sans:['var(--f-body)'], display:['var(--f-display)'], mono:['var(--f-mono)'] },
    },
  },
};
