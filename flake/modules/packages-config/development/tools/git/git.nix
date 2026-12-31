# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki
{
    homeManager = { pkgs, ... }: {
        # package summary: git -- version control, with delta as its diff pager
        # users-config/elly/elly-git/.gitconfig names delta as core.pager and
        # interactive.diffFilter and holds its settings, so only the package
        # is needed here.
        home.packages = with pkgs; [
            git
            delta
        ];
    };
}
