module.exports = {
    uiHost: '0.0.0.0',
    httpAdminRoot: '/admin',
    httpStatic: '/opt/grupo3-frontend',
    httpStaticRoot: '/painel',
    contextStorage: {
        default: { module: 'memory' },
        arquivo: { module: 'localfilesystem' }
    },
    editorTheme: { deployButton: { disabled: true } }
};
