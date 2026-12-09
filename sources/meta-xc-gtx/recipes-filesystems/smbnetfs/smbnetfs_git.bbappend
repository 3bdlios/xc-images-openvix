# libsmbclient links Samba's private libraries from ${libdir}/samba; let the
# configure link test find them (it reported "libsmbclient >= 3.5 required").
LDFLAGS:append = " -Wl,-rpath-link,${STAGING_LIBDIR}/samba"
