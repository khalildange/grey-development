module.exports = {
  content: ['./index.html', './developments/**/*.html', './about/*.html', './invest/*.html', './src/*.html'],
  theme: {
    extend: {
      colors: {
        charcoal:'#18191B', grey:'#878787', offwhite:'#FCFCFC', gold:'#DAA520',
        ink:'#F7F4ED', ink2:'#F0EBE0', panel:'#FCFAF5', line:'rgba(135,135,135,.30)',
        void:'#18191B', porcelain:'#18191B', body:'#18191B', muted:'#18191B',
        slate:'#18191B', stone:'#18191B', mist:'rgba(135,135,135,.30)',
        goldsoft:'#DAA520', golddeep:'#18191B', satin:'#DAA520',
        bronze:'#18191B', champagne:'#18191B',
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
