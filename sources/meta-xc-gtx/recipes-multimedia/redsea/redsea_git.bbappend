# The build host has no git-lfs; redsea's LFS files are test data, not needed to build.
SRC_URI:remove = "git://github.com/windytan/redsea.git;protocol=https;branch=master"
SRC_URI:prepend = "git://github.com/windytan/redsea.git;protocol=https;branch=master;lfs=0 "
