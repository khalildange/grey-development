module.exports = {
  content: ['./index.html', './developments/**/*.html', './about/*.html', './invest/*.html', './src/*.html', './privacy/*.html', './404.html'],
  theme: {
    extend: {
      colors: {
        // Warm architectural palette (see :root in index.html). gold follows --gold-rgb,
        // so it is bronze on light grounds and light bronze inside dark sections.
        charcoal:'#1A1917', grey:'#9A948A', offwhite:'#F7F5F0',
        gold:'rgb(var(--gold-rgb) / <alpha-value>)',
        ink:'#EFECE4', ink2:'#EFECE4', panel:'#F7F5F0', line:'#D8D3C8',
        void:'#1B1A18', porcelain:'#1A1917', body:'#4A4742', muted:'#6E6961',
        slate:'#6E6961', stone:'#6E6961', mist:'#D8D3C8',
        goldsoft:'rgb(var(--gold-rgb) / <alpha-value>)', golddeep:'#1A1917', satin:'rgb(var(--gold-rgb) / <alpha-value>)',
        bronze:'#1A1917', champagne:'#1A1917',
      },
      fontFamily: {
        sans: ['Century Gothic','URW Gothic','Avant Garde','Avenir Next','Avenir','Segoe UI','Arial','sans-serif'],
        display: ['Century Gothic','URW Gothic','Avant Garde','Avenir Next','Avenir','Segoe UI','Arial','sans-serif'],
        mono: ['Century Gothic','URW Gothic','Avenir Next','Avenir','Segoe UI','Arial','sans-serif'],
        quote: ['Century Gothic','URW Gothic','Avenir Next','Avenir','Segoe UI','Arial','sans-serif'],
      },
    },
  },
};
